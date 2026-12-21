import requests
import base64
import os
import time
from dotenv import load_dotenv


load_dotenv()

MAX_FILES = int(os.getenv("MAX_FILES", "200"))
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", "200000"))

CONNECT_TIMEOUT = 5
READ_TIMEOUT = 20
MAX_RETRIES = 2

RETRY_STATUS_CODES = {500, 502, 503, 504}

ALLOWED_EXTENSIONS = (
    ".py", ".js", ".ts", ".jsx", ".tsx",
    ".java", ".go", ".rs", ".cpp", ".c",
    ".md"
)


def _github_headers() -> dict:
    token = os.getenv("GITHUB_TOKEN")
    if not token:
        raise ValueError("GITHUB_TOKEN is not set. Add it to backend/.env.")

    return {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
    }

def _github_get(url: str) -> dict:

    headers = _github_headers()

    for attempt in range(MAX_RETRIES + 1):

        try:
            response = requests.get(
                url,
                headers=headers,
                timeout=(CONNECT_TIMEOUT, READ_TIMEOUT)
            )

        except (requests.Timeout, requests.ConnectionError):

            if attempt == MAX_RETRIES:
                raise

        else:
            if (
                response.status_code not in RETRY_STATUS_CODES
                or "Retry-After" in response.headers
                or attempt == MAX_RETRIES
            ):
                response.raise_for_status()
                return response.json()

        time.sleep(2 ** attempt)

    raise RuntimeError("GitHub request failed after retries")


def get_default_branch(owner: str, repo: str) -> str:

    url = f"https://api.github.com/repos/{owner}/{repo}"

    data = _github_get(url)

    return data["default_branch"]


def get_repo_tree(
    owner: str,
    repo: str,
    branch: str
) -> list[str]:

    url = (
        f"https://api.github.com/repos/{owner}/{repo}"
        f"/git/trees/{branch}?recursive=1"
    )

    data = _github_get(url)

    if data.get("truncated", False):
        raise ValueError(
            "Repository tree is too large. "
            "GitHub returned an incomplete file listing."
        )

    files = []

    for item in data["tree"]:

        if item["type"] != "blob":
            continue

        path = item["path"]

        if not path.endswith(ALLOWED_EXTENSIONS):
            continue

        files.append(path)

        if len(files) >= MAX_FILES:
            break

    return files


def get_file_content(
    owner: str,
    repo: str,
    path: str
) -> str | None:

    url = (
        f"https://api.github.com/repos/{owner}/{repo}"
        f"/contents/{path}"
    )

    data = _github_get(url)

    if data.get("size", 0) > MAX_FILE_SIZE:
        return None

    if data.get("encoding") != "base64":
        return None

    encoded = data.get("content")

    if not encoded:
        return None

    try:
        decoded = base64.b64decode(encoded).decode("utf-8")
    except UnicodeDecodeError:
        return None

    if len(decoded) > MAX_FILE_SIZE:
        return None

    return decoded


def load_repo(owner, repo):

    branch = get_default_branch(owner, repo)

    files = get_repo_tree(owner, repo, branch)

    documents = []

    for path in files:

        content = get_file_content(owner, repo, path)

        if content is None:
            continue

        documents.append(
            {
                "owner": owner,
                "repo": repo,
                "branch": branch,
                "path": path,
                "text": content
            }
        )

    return documents
