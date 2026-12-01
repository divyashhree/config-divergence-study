"""
GitHub repository discovery, metadata enrichment, and PR/issue mining.

Supports:
- GitHub API authentication via `GITHUB_TOKEN` environment variable or explicit token
- Code search & repository search with `Link` header pagination
- Rate-limit handling (403/429 with Retry-After and X-RateLimit-Reset) & retries
- Contributor count extraction
- Pull Request & Issue fetching for Stage 5 maintenance event linkage
- Incremental JSON checkpointing for resumable execution
"""
import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

from src.utils.config import get_section
from src.utils.logging_config import get_logger

logger = get_logger("github_search")

GITHUB_API = "https://api.github.com"


class GitHubSearchError(Exception):
    """Raised when a GitHub API request fails fatally."""
    pass


def _build_headers(token: str | None = None) -> dict[str, str]:
    resolved = token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    headers = {
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "ConfigDrift-Research-Pipeline/0.2",
    }
    if resolved:
        headers["Authorization"] = f"Bearer {resolved}"
    return headers


def _parse_next_link(link_header: str | None) -> str | None:
    """Parse RFC 5988 Link header for rel="next"."""
    if not link_header:
        return None
    for part in link_header.split(","):
        if 'rel="next"' in part:
            match = re.search(r"<([^>]+)>", part)
            if match:
                return match.group(1)
    return None


def _parse_last_page_from_link(link_header: str | None) -> int | None:
    """Extract total page count when per_page=1 (e.g., contributors count)."""
    if not link_header:
        return None
    for part in link_header.split(","):
        if 'rel="last"' in part:
            match = re.search(r"[?&]page=(\d+)", part)
            if match:
                return int(match.group(1))
    return None


def _request_with_retry(
    url: str,
    headers: dict[str, str],
    params: dict[str, Any] | None = None,
    retry_max: int = 3,
    retry_backoff_seconds: float = 60.0,
    timeout: int = 30,
) -> requests.Response:
    """Perform a GET request with rate-limit backoff and transient error retries."""
    attempt = 0
    while True:
        try:
            resp = requests.get(url, headers=headers, params=params, timeout=timeout)
        except requests.RequestException as e:
            attempt += 1
            if attempt > retry_max:
                raise GitHubSearchError(f"Request failed after {retry_max} retries: {e}") from e
            sleep_for = min(2 ** attempt, retry_backoff_seconds)
            logger.warning(f"Network error ({e}); retrying in {sleep_for:.1f}s ({attempt}/{retry_max})")
            time.sleep(sleep_for)
            continue

        if resp.status_code == 401:
            raise GitHubSearchError(
                "GitHub API authentication failed (401). Set GITHUB_TOKEN environment variable."
            )

        if resp.status_code in (403, 429):
            remaining = resp.headers.get("X-RateLimit-Remaining")
            retry_after = resp.headers.get("Retry-After")
            reset_time = resp.headers.get("X-RateLimit-Reset")

            if remaining == "0" or retry_after is not None or resp.status_code == 429:
                attempt += 1
                if attempt > retry_max:
                    raise GitHubSearchError(
                        f"GitHub rate limit exceeded after {retry_max} retries: {resp.text[:200]}"
                    )
                if retry_after and retry_after.isdigit():
                    wait = int(retry_after) + 1
                elif reset_time and reset_time.isdigit():
                    wait = max(int(reset_time) - int(time.time()), 1) + 1
                else:
                    wait = int(retry_backoff_seconds)
                capped = min(wait, 180)
                logger.warning(
                    f"Rate limited ({resp.status_code}). Waiting {capped}s (attempt {attempt}/{retry_max})"
                )
                time.sleep(capped)
                continue
            raise GitHubSearchError(f"GitHub API forbidden (403): {resp.text[:200]}")

        if resp.status_code >= 500:
            attempt += 1
            if attempt > retry_max:
                raise GitHubSearchError(f"GitHub server error {resp.status_code}")
            time.sleep(min(5 * attempt, 30))
            continue

        return resp


def search_repositories(
    queries: list[str] | None = None,
    token: str | None = None,
    max_results_per_query: int = 100,
    min_stars: int | None = None,
    rate_limit_pause: float = 2.0,
    search_mode: str = "code",
    checkpoint_path: Path | None = None,
) -> list[dict[str, Any]]:
    """
    Search GitHub for candidate Kubernetes repositories.

    Args:
        queries: Search queries (defaults to `discovery.github_search_queries` in study_config.yaml).
        token: GitHub token (falls back to `GITHUB_TOKEN` env var).
        max_results_per_query: Maximum candidate items to inspect per query (GitHub caps at 1000).
        min_stars: Minimum star count filter (applied in repo search & post-enrichment).
        rate_limit_pause: Polite pause between requests in seconds.
        search_mode: `'code'` (`/search/code`) or `'repositories'` (`/search/repositories`).
        checkpoint_path: Optional JSON file for incremental checkpointing/resume.
    """
    disc_cfg = get_section("discovery")
    if queries is None:
        queries = disc_cfg.get("github_search_queries", [])
    if min_stars is None:
        min_stars = int(disc_cfg.get("min_stars", 5))
    retry_max = int(disc_cfg.get("retry_max", 3))
    retry_backoff = float(disc_cfg.get("retry_backoff_seconds", 60))

    headers = _build_headers(token)
    all_repos: dict[str, dict[str, Any]] = {}

    if checkpoint_path and Path(checkpoint_path).exists():
        for c in load_candidates(Path(checkpoint_path)):
            if c.get("repo_id"):
                all_repos[c["repo_id"]] = c
        logger.info(f"Resumed {len(all_repos)} candidates from checkpoint {checkpoint_path}")

    endpoint = f"{GITHUB_API}/search/code" if search_mode == "code" else f"{GITHUB_API}/search/repositories"

    for query in queries:
        logger.info(f"Searching ({search_mode}): {query}")
        next_url: str | None = endpoint
        params: dict[str, Any] | None = {"q": query, "per_page": 100, "page": 1}
        inspected = 0

        while next_url and inspected < min(max_results_per_query, 1000):
            try:
                resp = _request_with_retry(
                    next_url,
                    headers=headers,
                    params=params,
                    retry_max=retry_max,
                    retry_backoff_seconds=retry_backoff,
                )
            except GitHubSearchError as e:
                logger.error(f"GitHub search aborted for '{query}': {e}")
                break

            if resp.status_code == 422:
                logger.warning(f"Invalid search query '{query}': {resp.text[:200]}")
                break

            resp.raise_for_status()
            data = resp.json()
            items = data.get("items", [])
            if not items:
                break

            for item in items:
                inspected += 1
                if search_mode == "code":
                    repo = item.get("repository", {})
                    found_file = item.get("path", "")
                else:
                    repo = item
                    found_file = ""

                full_name = repo.get("full_name", "")
                if not full_name:
                    continue

                stars = repo.get("stargazers_count")
                if stars is not None and stars < min_stars:
                    continue

                if full_name not in all_repos:
                    all_repos[full_name] = {
                        "repo_id": full_name,
                        "url": repo.get("html_url", f"https://github.com/{full_name}"),
                        "clone_url": repo.get("clone_url", f"https://github.com/{full_name}.git"),
                        "description": repo.get("description", "") or "",
                        "private": repo.get("private", False),
                        "fork": repo.get("fork", False),
                        "found_via_query": query,
                        "found_files": [found_file] if found_file else [],
                    }
                    if stars is not None:
                        all_repos[full_name]["stars"] = stars
                elif found_file and found_file not in all_repos[full_name].get("found_files", []):
                    all_repos[full_name].setdefault("found_files", []).append(found_file)

                if inspected >= max_results_per_query:
                    break

            next_url = _parse_next_link(resp.headers.get("Link"))
            params = None  # Subsequent pagination URLs already include query parameters
            time.sleep(rate_limit_pause)

        if checkpoint_path:
            save_candidates(list(all_repos.values()), Path(checkpoint_path))

    logger.info(f"Total unique candidates discovered: {len(all_repos)}")
    return list(all_repos.values())


def _fetch_contributors_count(
    repo_id: str,
    headers: dict[str, str],
    retry_max: int = 3,
) -> int | None:
    """Fetch contributor count efficiently via per_page=1 Link header."""
    try:
        resp = _request_with_retry(
            f"{GITHUB_API}/repos/{repo_id}/contributors",
            headers=headers,
            params={"per_page": 1, "anon": "true"},
            retry_max=retry_max,
        )
        if resp.status_code != 200:
            return None
        last_page = _parse_last_page_from_link(resp.headers.get("Link"))
        if last_page is not None:
            return last_page
        data = resp.json()
        return len(data) if isinstance(data, list) else None
    except Exception:
        return None


def enrich_repository_metadata(
    candidates: list[dict[str, Any]],
    token: str | None = None,
    rate_limit_pause: float = 1.0,
    min_stars: int | None = None,
    checkpoint_path: Path | None = None,
) -> list[dict[str, Any]]:
    """
    Fetch full repository metadata (stars, forks, dates, template status, contributors).

    Resumes transparently from `checkpoint_path` if partial enrichment exists.
    Enforces `min_stars` when specified without silently dropping repos on transient rate limits.
    """
    disc_cfg = get_section("discovery")
    if min_stars is None:
        min_stars = int(disc_cfg.get("min_stars", 0))
    retry_max = int(disc_cfg.get("retry_max", 3))
    retry_backoff = float(disc_cfg.get("retry_backoff_seconds", 60))

    headers = _build_headers(token)
    enriched: list[dict[str, Any]] = []

    for i, candidate in enumerate(candidates):
        if candidate.get("enriched_at") and "stars" in candidate:
            if candidate["stars"] >= min_stars:
                enriched.append(candidate)
            continue

        repo_id = candidate["repo_id"]
        logger.info(f"Enriching {i + 1}/{len(candidates)}: {repo_id}")

        try:
            resp = _request_with_retry(
                f"{GITHUB_API}/repos/{repo_id}",
                headers=headers,
                retry_max=retry_max,
                retry_backoff_seconds=retry_backoff,
            )
            if resp.status_code == 404:
                candidate["enrichment_error"] = "404 Not Found"
                enriched.append(candidate)
                continue

            resp.raise_for_status()
            data = resp.json()
            contrib_count = _fetch_contributors_count(repo_id, headers, retry_max=retry_max)

            stars = data.get("stargazers_count", 0)
            candidate.update({
                "url": data.get("html_url", candidate.get("url", "")),
                "clone_url": data.get("clone_url", f"https://github.com/{repo_id}.git"),
                "description": data.get("description") or candidate.get("description", ""),
                "stars": stars,
                "forks": data.get("forks_count", 0),
                "language": data.get("language", ""),
                "created_at": data.get("created_at", ""),
                "pushed_at": data.get("pushed_at", ""),
                "size_kb": data.get("size", 0),
                "open_issues": data.get("open_issues_count", 0),
                "default_branch": data.get("default_branch", "main"),
                "license": (data.get("license") or {}).get("spdx_id", ""),
                "archived": bool(data.get("archived", False)),
                "fork": bool(data.get("fork", False)),
                "is_template": bool(data.get("is_template", False)),
                "topics": data.get("topics", []),
                "contributors_count": contrib_count,
                "enriched_at": datetime.now(timezone.utc).isoformat(),
            })

            if stars >= min_stars:
                enriched.append(candidate)
            else:
                logger.info(f"Filtered {repo_id}: stars {stars} < {min_stars}")

            if checkpoint_path and (i + 1) % 10 == 0:
                save_candidates(candidates, Path(checkpoint_path))
            time.sleep(rate_limit_pause)

        except (GitHubSearchError, requests.RequestException) as e:
            logger.error(f"Failed to enrich {repo_id}: {e}")
            candidate["enrichment_error"] = str(e)
            enriched.append(candidate)

    if checkpoint_path:
        save_candidates(candidates, Path(checkpoint_path))
    return enriched


def fetch_pull_requests(
    repo_id: str,
    token: str | None = None,
    state: str = "all",
    max_pages: int = 5,
    rate_limit_pause: float = 0.5,
) -> list[dict[str, Any]]:
    """Fetch PR metadata (number, title, body, state, merge_commit_sha, labels) for Stage 5."""
    headers = _build_headers(token)
    prs: list[dict[str, Any]] = []
    next_url: str | None = f"{GITHUB_API}/repos/{repo_id}/pulls"
    params: dict[str, Any] | None = {"state": state, "per_page": 100, "sort": "updated", "direction": "desc"}
    page = 0

    while next_url and page < max_pages:
        page += 1
        try:
            resp = _request_with_retry(next_url, headers=headers, params=params)
            if resp.status_code != 200:
                break
            data = resp.json()
            if not data:
                break
            for pr in data:
                prs.append({
                    "number": pr.get("number"),
                    "title": pr.get("title", ""),
                    "body": pr.get("body") or "",
                    "state": pr.get("state", ""),
                    "merged_at": pr.get("merged_at"),
                    "merge_commit_sha": pr.get("merge_commit_sha"),
                    "created_at": pr.get("created_at"),
                    "labels": [lbl.get("name", "") for lbl in pr.get("labels", [])],
                    "html_url": pr.get("html_url", ""),
                })
            next_url = _parse_next_link(resp.headers.get("Link"))
            params = None
            time.sleep(rate_limit_pause)
        except GitHubSearchError as e:
            logger.warning(f"PR fetch stopped for {repo_id}: {e}")
            break
    return prs


def fetch_issues(
    repo_id: str,
    token: str | None = None,
    state: str = "all",
    max_pages: int = 5,
    rate_limit_pause: float = 0.5,
) -> list[dict[str, Any]]:
    """Fetch GitHub issues (excluding PRs) for Stage 5 maintenance linkage."""
    headers = _build_headers(token)
    issues: list[dict[str, Any]] = []
    next_url: str | None = f"{GITHUB_API}/repos/{repo_id}/issues"
    params: dict[str, Any] | None = {"state": state, "per_page": 100}
    page = 0

    while next_url and page < max_pages:
        page += 1
        try:
            resp = _request_with_retry(next_url, headers=headers, params=params)
            if resp.status_code != 200:
                break
            data = resp.json()
            if not data:
                break
            for issue in data:
                if "pull_request" in issue:
                    continue
                issues.append({
                    "number": issue.get("number"),
                    "title": issue.get("title", ""),
                    "body": issue.get("body") or "",
                    "state": issue.get("state", ""),
                    "created_at": issue.get("created_at"),
                    "closed_at": issue.get("closed_at"),
                    "labels": [lbl.get("name", "") for lbl in issue.get("labels", [])],
                    "html_url": issue.get("html_url", ""),
                })
            next_url = _parse_next_link(resp.headers.get("Link"))
            params = None
            time.sleep(rate_limit_pause)
        except GitHubSearchError as e:
            logger.warning(f"Issue fetch stopped for {repo_id}: {e}")
            break
    return issues


def save_candidates(candidates: list[dict[str, Any]], output_path: Path) -> None:
    """Save candidate list as JSON for resumable processing."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "collected_at": datetime.now(timezone.utc).isoformat(),
                "total_candidates": len(candidates),
                "candidates": candidates,
            },
            f,
            indent=2,
            default=str,
        )
    logger.info(f"Saved {len(candidates)} candidates to {output_path}")


def load_candidates(input_path: Path) -> list[dict[str, Any]]:
    """Load previously saved candidates."""
    with open(input_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("candidates", [])
