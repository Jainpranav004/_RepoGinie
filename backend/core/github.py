import requests
import base64
import os
import time
from urllib.parse import quote

from concurrent.futures import ThreadPoolExecutor
from dotenv import load_dotenv


load_dotenv()

MAX_FILES = int(os.getenv("MAX_FILES", "200"))
MAX_FILE_SIZE = int(os.getenv("MAX_FILE_SIZE", "200000"))

CONNECT_TIMEOUT = 5
READ_TIMEOUT = 20
MAX_RETRIES = 2

MAX_WORKERS = min(
    max(int(os.getenv("MAX_WORKERS", "5")), 1),
    10
)

RETRY_STATUS_CODES = {500, 502, 503, 504}

ALLOWED_EXTENSIONS = (
    # Python
    ".py",

    # JavaScript and TypeScript
    ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs",

    # Backend languages
    ".java", ".go", ".rs", ".php", ".rb",
    ".cs", ".kt", ".scala",

    # C and C++
    ".c", ".cpp", ".h", ".hpp",

    # Frontend
    ".html", ".css", ".scss", ".vue", ".svelte",

    # Database
    ".sql", ".prisma",

    # Documentation
    ".md", ".mdx", ".rst",

    # Shell scripts
    ".sh", ".bash"
)

ALLOWED_FILES = {
    "package.json",
    "tsconfig.json",
    "requirements.txt",
    "pyproject.toml",
    "dockerfile",
    "makefile",
    "pom.xml",
    "go.mod",
    "cargo.toml",
    "build.gradle",
}

EXCLUDED_DIRECTORIES = {
    ".git",
    ".next",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
    "coverage",
    "vendor",
    ".pytest_cache",
    ".mypy_cache",
    ".idea",
    ".vscode",
    ".cache",
    ".terraform",
    ".ssh",
    "secrets",
}

EXCLUDED_SUFFIXES = (
    ".min.js",
    ".min.css",
    ".bundle.js",
    ".generated.ts",
    ".generated.js",
    ".map",
    ".lock",
    ".pem",
    ".key",
    ".p12",
    ".pfx",
    ".crt",
)

SENSITIVE_PREFIXES = (
    ".env",
    "credentials.",
    "secrets.",
    "secret.",
    "private_key.",
    "service-account.",
    "id_rsa",
    "id_ed25519",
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

def get_commit_sha(
    owner: str,
    repo: str,
    branch: str
) -> str:

    encoded_branch = quote(branch, safe="")

    url = (
        f"https://api.github.com/repos/{owner}/{repo}"
        f"/commits/{encoded_branch}"
    )

    data = _github_get(url)

    return data["sha"]    

def get_repo_tree(
    owner: str,
    repo: str,
    commit_sha: str
) -> list[dict]:

    url = (
        f"https://api.github.com/repos/{owner}/{repo}"
        f"/git/trees/{commit_sha}?recursive=1"
    )

    data = _github_get(url)

    if data.get("truncated", False):
        raise ValueError(
            "Repository tree is too large. "
            "GitHub returned an incomplete file listing."
        )

    files = [
        {
            "path": item["path"],
            "file_sha": item["sha"]
        }
        for item in data["tree"]
        if should_index_file(item)
    ]

    return files[:MAX_FILES]

def should_index_file(item: dict) -> bool:

    # Only process regular files
    if item.get("type") != "blob":
        return False

    # Skip symbolic links
    if item.get("mode") == "120000":
        return False

    path = item.get("path", "").lower()

    if not path:
        return False

    # Check file size before downloading
    size = item.get("size")

    if not isinstance(size, int):
        return False

    if size <= 0 or size > MAX_FILE_SIZE:
        return False

    # Separate directories and filename
    *directories, filename = path.split("/")

    # Skip unwanted directories
    if EXCLUDED_DIRECTORIES.intersection(directories):
        return False

    # Skip potentially sensitive files
    if filename.startswith(SENSITIVE_PREFIXES):
        return False

    # Skip generated and unnecessary files
    if filename.endswith(EXCLUDED_SUFFIXES):
        return False

    # Allow selected configuration files
    if filename in ALLOWED_FILES:
        return True

    # Allow supported source code files
    return filename.endswith(ALLOWED_EXTENSIONS)

def get_file_content(
    owner: str,
    repo: str,
    path: str,
    commit_sha: str
) -> str | None:

    encoded_path = quote(path, safe="/")

    url = (
        f"https://api.github.com/repos/{owner}/{repo}"
        f"/contents/{encoded_path}?ref={commit_sha}"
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
        raw_content = base64.b64decode(encoded)

        if len(raw_content) > MAX_FILE_SIZE:
            return None

        if raw_content.startswith((b"\xff\xfe", b"\xfe\xff")):
            decoded = raw_content.decode("utf-16")
        else:
            decoded = raw_content.decode("utf-8-sig")

        # Skip binary and empty content
        if "\x00" in decoded or not decoded.strip():
            return None

        return decoded

    except (UnicodeDecodeError, ValueError):
        return None

def load_repo(owner: str, repo: str) -> list[dict]:

    branch = get_default_branch(owner, repo)

    commit_sha = get_commit_sha(owner, repo, branch)

    files = get_repo_tree(owner, repo, commit_sha)

    if not files:
        return []

    def fetch(file: dict) -> str | None:

        try:
            return get_file_content(
                owner,
                repo,
                file["path"],
                commit_sha
            )

        except Exception as exc:
            raise RuntimeError(
                f"Failed to download {file['path']}"
            ) from exc

    documents = []

    with ThreadPoolExecutor(
        max_workers=MAX_WORKERS
    ) as pool:

        results = pool.map(fetch, files)

        for file, content in zip(files, results):

            if content is None:
                continue

            documents.append(
                {
                    "owner": owner,
                    "repo": repo,
                    "branch": branch,
                    "commit_sha": commit_sha,
                    "file_sha": file["file_sha"],
                    "path": file["path"],
                    "text": content
                }
            )

    return documents