"""
Git operations utility: safe clone, checkout, log extraction, historical file access.

Uses the Git CLI for reliability, transparency, and non-destructive history recovery.
"""
import fnmatch
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.utils.logging_config import get_logger

logger = get_logger("git_ops")

_FIELD_SEP = "\x1f"  # ASCII Unit Separator — safe for commit subjects/bodies
_RECORD_SEP = "\x1e"  # ASCII Record Separator


class GitError(Exception):
    """Raised when a git operation fails."""
    pass


def clone_repo(
    url: str,
    dest: Path,
    shallow: bool = False,
    depth: int = 1,
    checkout: bool = True,
    timeout: int = 300,
) -> Path:
    """
    Clone a git repository (full history by default for longitudinal snapshots).

    Args:
        url: Repository URL (HTTPS).
        dest: Destination directory.
        shallow: If True, perform a shallow clone.
        depth: Clone depth if shallow.
        checkout: If True (default), populate the working tree. Eligibility and
            parsing inspect files on disk, so a bare/no-checkout clone is only
            appropriate for history-only operations.
        timeout: Clone timeout in seconds (default 300).

    Returns:
        Path to cloned repository.
    """
    dest = Path(dest)
    if dest.exists():
        logger.info(f"Repository already exists at {dest}, skipping clone")
        return dest

    dest.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["git", "clone"]
    if not checkout:
        cmd.append("--no-checkout")
    if shallow:
        cmd.extend(["--depth", str(depth)])
    cmd.extend([url, str(dest)])

    logger.info(f"Cloning {url} -> {dest}")
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if result.returncode != 0:
            raise GitError(f"git clone failed: {result.stderr.strip()}")
        logger.info(f"Clone successful: {dest}")
        return dest
    except subprocess.TimeoutExpired:
        if dest.exists():
            shutil.rmtree(dest, ignore_errors=True)
        raise GitError(f"git clone timed out for {url}")


def checkout(repo_path: Path, ref: str = "HEAD") -> str:
    """Checkout a specific ref (branch, tag, or SHA). Returns resolved SHA."""
    _run_git(repo_path, ["checkout", ref, "--force"])
    sha = _run_git(repo_path, ["rev-parse", "HEAD"]).strip()
    logger.debug(f"Checked out {ref} -> {sha}")
    return sha


def get_head_sha(repo_path: Path) -> str:
    """Get the current HEAD commit SHA."""
    return _run_git(repo_path, ["rev-parse", "HEAD"]).strip()


def get_default_branch(repo_path: Path) -> str:
    """Resolve the active or symbolic default branch name."""
    try:
        branch = _run_git(repo_path, ["rev-parse", "--abbrev-ref", "HEAD"]).strip()
        if branch and branch != "HEAD":
            return branch
    except GitError:
        pass
    try:
        ref = _run_git(repo_path, ["symbolic-ref", "refs/remotes/origin/HEAD"]).strip()
        return ref.split("/")[-1]
    except GitError:
        return "HEAD"


def is_shallow_clone(repo_path: Path) -> bool:
    """Check whether the repository is a shallow clone with incomplete history."""
    try:
        out = _run_git(repo_path, ["rev-parse", "--is-shallow-repository"]).strip().lower()
        return out == "true"
    except GitError:
        return False


def get_commit_date(repo_path: Path, commit_sha: str = "HEAD") -> str:
    """Return the committer ISO-8601 UTC timestamp for a commit SHA."""
    raw = _run_git(repo_path, ["show", "-s", "--format=%cI", commit_sha]).strip()
    dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    return dt.astimezone(timezone.utc).isoformat()


def get_file_at_commit(repo_path: Path, commit_sha: str, file_path: str) -> str | None:
    """Retrieve file contents at a specific commit without checkout."""
    try:
        return _run_git(repo_path, ["show", f"{commit_sha}:{file_path}"])
    except GitError:
        return None


def get_commit_log(
    repo_path: Path,
    max_count: int | None = 500,
    since: str | None = None,
    until: str | None = None,
    paths: list[str] | None = None,
    ref: str = "HEAD",
    include_body: bool = False,
) -> list[dict[str, Any]]:
    """
    Extract commit log entries using safe ASCII record/field separators.

    Returns list of dicts with sha, date, author, author_email, message, body, parents.
    """
    body_fmt = f"{_FIELD_SEP}%b" if include_body else ""
    fmt = f"{_RECORD_SEP}%H{_FIELD_SEP}%cI{_FIELD_SEP}%an{_FIELD_SEP}%ae{_FIELD_SEP}%P{_FIELD_SEP}%s{body_fmt}"
    cmd = ["log", ref, f"--format={fmt}"]
    if max_count is not None:
        cmd.append(f"--max-count={max_count}")
    if since:
        cmd.append(f"--since={since}")
    if until:
        cmd.append(f"--until={until}")
    if paths:
        cmd.append("--")
        cmd.extend(paths)

    try:
        output = _run_git(repo_path, cmd)
    except GitError as e:
        logger.warning(f"git log failed in {repo_path}: {e}")
        return []

    commits = []
    for record in output.split(_RECORD_SEP):
        record = record.strip()
        if not record:
            continue
        parts = record.split(_FIELD_SEP)
        if len(parts) < 6:
            continue
        sha, date_str, author, email, parents_str, subject = parts[:6]
        body = parts[6].strip() if include_body and len(parts) > 6 else ""
        try:
            dt_utc = datetime.fromisoformat(date_str.strip().replace("Z", "+00:00")).astimezone(
                timezone.utc
            ).isoformat()
        except ValueError:
            dt_utc = date_str.strip()
        commits.append({
            "sha": sha.strip(),
            "date": dt_utc,
            "raw_date": date_str.strip(),
            "author": author.strip(),
            "author_email": email.strip(),
            "parents": [p for p in parents_str.strip().split() if p],
            "message": subject.strip(),
            "body": body,
        })
    return commits


def get_changed_files(repo_path: Path, commit_sha: str) -> list[str]:
    """Get list of files changed in a commit (including root commit)."""
    try:
        output = _run_git(
            repo_path,
            ["diff-tree", "--root", "--no-commit-id", "-r", "--name-only", commit_sha],
        )
        return [f for f in output.strip().split("\n") if f.strip()]
    except GitError:
        return []


def get_changed_files_status(repo_path: Path, commit_sha: str) -> list[dict[str, str]]:
    """
    Get changed files with git status codes (A, M, D, R...) and rename targets.

    Uses `-M` for rename detection and `--root` for initial commits.
    """
    try:
        output = _run_git(
            repo_path,
            ["diff-tree", "--root", "--no-commit-id", "-r", "-M", "--name-status", commit_sha],
        )
    except GitError:
        return []

    changes: list[dict[str, str]] = []
    for line in output.strip().split("\n"):
        if not line.strip():
            continue
        cols = line.split("\t")
        status = cols[0].strip()
        if status.startswith("R") and len(cols) >= 3:
            changes.append({
                "status": "R",
                "old_path": cols[1].strip(),
                "path": cols[2].strip(),
            })
        elif status.startswith("C") and len(cols) >= 3:
            changes.append({
                "status": "C",
                "old_path": cols[1].strip(),
                "path": cols[2].strip(),
            })
        elif len(cols) >= 2:
            changes.append({
                "status": status[0],
                "old_path": "",
                "path": cols[1].strip(),
            })
    return changes


def get_file_diff(repo_path: Path, commit_sha: str, file_path: str) -> tuple[str | None, str | None]:
    """
    Return `(before_content, after_content)` for a file at `commit_sha`.

    Uses `commit_sha^` as parent (None if root commit or added file).
    """
    after = get_file_at_commit(repo_path, commit_sha, file_path)
    before = None
    try:
        parents = _run_git(repo_path, ["rev-list", "--parents", "-n", "1", commit_sha]).strip().split()
        if len(parents) > 1:
            parent_sha = parents[1]
            before = get_file_at_commit(repo_path, parent_sha, file_path)
    except GitError:
        pass
    return before, after


def list_files_at_commit(repo_path: Path, commit_sha: str, pattern: str = "") -> list[str]:
    """List files in the repository tree at a specific commit."""
    output = _run_git(repo_path, ["ls-tree", "-r", "--name-only", commit_sha])
    files = [f for f in output.strip().split("\n") if f.strip()]
    if pattern:
        files = [f for f in files if fnmatch.fnmatch(f, pattern)]
    return files


def get_contributor_count(repo_path: Path) -> int:
    """Count distinct contributors in repository git history (by lowercased email)."""
    try:
        output = _run_git(repo_path, ["log", "--format=%ae"])
        emails = {e.strip().lower() for e in output.splitlines() if e.strip()}
        return len(emails)
    except GitError:
        return 0


def extract_pr_issue_refs(text: str) -> dict[str, list[str]]:
    """Extract GitHub PR/issue references like `#123` or `owner/repo#123` from text."""
    if not text:
        return {"issue_or_pr_refs": [], "revert_targets": []}
    refs = sorted(set(re.findall(r"(?:[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)?#\d+", text)))
    reverts = sorted(set(re.findall(r"This reverts commit ([0-9a-f]{7,40})", text, re.IGNORECASE)))
    return {
        "issue_or_pr_refs": refs,
        "revert_targets": reverts,
    }


def _run_git(repo_path: Path, args: list[str]) -> str:
    """Run a git command in the specified repository."""
    cmd = ["git", "-C", str(Path(repo_path))] + args
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=120,
            encoding="utf-8",
            errors="replace",
        )
        if result.returncode != 0:
            raise GitError(f"git {' '.join(args[:2])} failed: {result.stderr.strip()}")
        return result.stdout
    except subprocess.TimeoutExpired:
        raise GitError(f"git command timed out: {' '.join(args[:2])}")
