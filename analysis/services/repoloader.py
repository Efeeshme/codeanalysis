import base64
import os
import requests
from typing import Dict, Tuple

MAX_FILES = 20
MAX_TOTAL_CHARS = 15000
MAX_FILE_CHARS = 3000

SOURCE_EXTENSIONS = {".py", ".js", ".ts", ".java", ".cpp", ".go", ".rs"}
CONFIG_EXTENSIONS = {".json", ".yml", ".yaml", ".toml", ".txt"}
ALLOWED_EXTENSIONS = SOURCE_EXTENSIONS | CONFIG_EXTENSIONS

IGNORED_DIRS = {
    "node_modules",
    "venv",
    ".venv",
    "__pycache__",
    "migrations",
    "dist",
    "build",
    ".git",
}

DENYLIST_FILENAMES = {
    ".env",
    ".env.local",
    ".env.production",
    ".env.development",
}


def _get_repo_path(github_url: str) -> str:
    if not github_url.startswith("https://github.com/"):
        raise ValueError("Invalid GitHub repository URL.")
    return github_url.replace("https://github.com/", "").strip("/")


def _github_get(url: str, token: str) -> requests.Response:
    return requests.get(
        url,
        headers={
            "Authorization": f"token {token}",
            "User-Agent": "codeanalysis-bot",
        },
        timeout=20,
    )


def _is_allowed_file(name: str) -> bool:
    if name in DENYLIST_FILENAMES:
        return False
    _, ext = os.path.splitext(name)
    return ext.lower() in ALLOWED_EXTENSIONS


def _fetch_file(file_url: str, token: str) -> str | None:
    r = _github_get(file_url, token)
    if r.status_code != 200:
        return None

    data = r.json()
    if data.get("encoding") != "base64":
        return None

    try:
        return base64.b64decode(data["content"]).decode("utf-8", errors="ignore")
    except Exception:
        return None


def _walk(api_url: str, token: str, files: Dict[str, str], budget: int) -> Tuple[Dict[str, str], int]:
    if len(files) >= MAX_FILES or budget <= 0:
        return files, budget

    r = _github_get(api_url, token)
    if r.status_code != 200:
        print(f"[GITHUB_FETCH_FAIL] url={api_url} status={r.status_code}")
        return files, budget

    items = r.json()
    if not isinstance(items, list):
        return files, budget

    for item in items:
        if item.get("type") == "dir" and item.get("name") not in IGNORED_DIRS:
            files, budget = _walk(item["url"], token, files, budget)

    for ext_group in (SOURCE_EXTENSIONS, CONFIG_EXTENSIONS):
        for item in items:
            if len(files) >= MAX_FILES or budget <= 0:
                break
            if item.get("type") != "file":
                continue

            path = item.get("path")
            name = item.get("name")
            if not path or not name or path in files:
                continue

            _, ext = os.path.splitext(name)
            if ext.lower() not in ext_group or not _is_allowed_file(name):
                continue

            content = _fetch_file(item["url"], token)
            if not content:
                continue

            trimmed = content[: min(len(content), MAX_FILE_CHARS, budget)]
            files[path] = trimmed
            budget -= len(trimmed)

    return files, budget


def fetch_project_code(github_url: str, token: str) -> Dict[str, str]:
    if not token or not token.startswith("ghp_"):
        raise ValueError("Valid GitHub token is required.")

    repo_path = _get_repo_path(github_url)
    root_api = f"https://api.github.com/repos/{repo_path}/contents"

    files, _ = _walk(root_api, token, {}, MAX_TOTAL_CHARS)
    return files