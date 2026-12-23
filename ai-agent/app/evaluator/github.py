"""Reads a public GitHub repository through the API. The repository is never cloned or run."""
import re
from urllib.parse import quote

from app.core.config import Settings

from .documents import PER_SOURCE, priority, readable
from .http import fetch, fetch_json

REPO = re.compile(r"^https://github\.com/([A-Za-z0-9-]{1,39})/([A-Za-z0-9._-]{1,100}?)(?:\.git)?/?$")


def read_repository(url: str, settings: Settings) -> tuple[dict[str, str], list[str]]:
    match = REPO.match(url or "")
    if not match or match[2] in (".", ".."):
        return {}, ["No readable GitHub repository address was submitted."]
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "forge-ai-agent"}
    if token := settings.github_token.get_secret_value():
        headers["Authorization"] = f"Bearer {token}"
    base = f"{settings.github_api_url}/repos/{match[1]}/{match[2]}"
    try:
        info = fetch_json(base, limit=200_000, headers=headers)
        tree = fetch_json(f"{base}/git/trees/{quote(info['default_branch'], safe='')}?recursive=1", limit=4_000_000, headers=headers)
        entries = [e for e in tree.get("tree", []) if e.get("type") == "blob"]
    except Exception:
        return {}, ["The GitHub repository could not be read (private, missing or rate limited). It was not penalised."]
    sources = {"repository:structure": "\n".join(e["path"] for e in entries[:400])[:PER_SOURCE]}
    picked = sorted((e for e in entries if readable(e["path"]) and e.get("size", 0) <= 60_000), key=lambda e: priority(e["path"]))
    used = 0
    for entry in picked[:20]:
        try:
            raw = fetch(f"{base}/contents/{quote(entry['path'])}", limit=80_000,
                        headers={**headers, "Accept": "application/vnd.github.raw+json"})
        except Exception:
            continue
        text = raw.decode("utf-8", "replace")[:8000]
        sources[f"repository:{entry['path']}"] = text
        used += len(text)
        if used > 60_000:
            break
    limitations = ["Only a sample of repository files was read; no code was executed."]
    if tree.get("truncated"):
        limitations.append("The repository is too large to list completely.")
    return sources, limitations
