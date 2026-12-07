"""GitHub issue executor. Defaults to safe mock mode."""
import os
import httpx
from dotenv import load_dotenv

load_dotenv()


def create_github_issue(title: str, body: str = "") -> dict:
    mode = os.getenv("EXECUTION_MODE", "mock").strip().lower()

    if mode == "mock":
        # No network call is made in mock mode.
        return {
            "mode": "mock",
            "message": "Demo successful: GitHub issue creation was simulated.",
            "issue_title": title,
            "issue_url": "https://github.com/example/demo/issues/1",
        }

    if mode != "github":
        raise ValueError("EXECUTION_MODE must be either 'mock' or 'github'.")

    token = os.getenv("GITHUB_TOKEN")
    repository = os.getenv("GITHUB_REPOSITORY")
    if not token or not repository or "/" not in repository:
        raise RuntimeError(
            "GitHub mode requires GITHUB_TOKEN and GITHUB_REPOSITORY=owner/repo."
        )

    owner, repo = repository.split("/", 1)
    url = f"https://api.github.com/repos/{owner}/{repo}/issues"
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    response = httpx.post(
        url,
        headers=headers,
        json={"title": title, "body": body},
        timeout=20.0,
    )
    if response.status_code >= 400:
        raise RuntimeError(f"GitHub API returned {response.status_code}: {response.text[:500]}")
    data = response.json()
    return {
        "mode": "github",
        "message": "GitHub issue created successfully.",
        "issue_number": data.get("number"),
        "issue_url": data.get("html_url"),
    }
