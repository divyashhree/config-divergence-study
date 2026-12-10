# GitHub Token Configuration

## Quick Setup

The ConfigDrift pipeline requires a GitHub Personal Access Token for API access during cohort discovery.

### Step 1: Create a Personal Access Token

1. Go to: https://github.com/settings/tokens
2. Click: **"Generate new token"** → **"Generate new token (classic)"**
3. Set expiration: 90 days or longer
4. Grant scope: **`public_repo`** (read-only access to public repositories)
5. Click: **"Generate token"**
6. Copy the token (you'll only see it once)

### Step 2: Configure GITHUB_TOKEN

**Option A: Windows PowerShell (Temporary)**
```powershell
$env:GITHUB_TOKEN='ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxx'
```

**Option B: Windows Command Prompt (Temporary)**
```cmd
set GITHUB_TOKEN=ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

**Option C: .env File (Persistent, Recommended)**

Create a file named `.env` in the project root:
```
GITHUB_TOKEN=ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

The file is automatically gitignored and won't be committed.

**Option D: Linux/macOS (Temporary)**
```bash
export GITHUB_TOKEN='ghp_xxxxxxxxxxxxxxxxxxxxxxxxxxxxx'
```

### Step 3: Verify Configuration

Run the setup verification script:
```bash
python setup_github_token.py
```

This will:
- Check for GITHUB_TOKEN in environment and .env file
- Test the token with a GitHub API call
- Report the authenticated username
- Provide setup instructions if token is missing

## Token Permissions

The token requires only **`public_repo`** scope for read-only access to:
- Repository metadata (contributors, commits, etc.)
- Pull requests and issues (for maintenance linkage)
- Code search (for cohort discovery)

Do not grant additional scopes.

## Security

- **Never commit .env files to git** (already in .gitignore)
- **Never print or log the token value**
- **Rotate tokens regularly** (use 90-day expiration)
- **Use GitHub's token scanning** to revoke exposed tokens

## Token Locations (Priority Order)

The pipeline checks for `GITHUB_TOKEN` in this order:

1. Explicit token parameter (if passed to function)
2. `GITHUB_TOKEN` environment variable
3. `GH_TOKEN` environment variable (fallback)

If no token is found, the pipeline will work with rate-limited unauthenticated requests (60 req/hr).

## Troubleshooting

**"GitHub API authentication failed (401)"**
- Token is invalid, expired, or malformed
- Create a new token at https://github.com/settings/tokens

**"Insufficient permissions (403)"**
- Token scope is too restrictive
- Regenerate token with `public_repo` scope

**"Token not found"**
- .env file is not in project root directory
- Environment variable not set before running pipeline
- Run `python setup_github_token.py` to verify

## References

- GitHub Docs: https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/managing-your-personal-access-tokens
- API Rate Limiting: https://docs.github.com/en/rest/overview/rate-limits-for-the-rest-api
