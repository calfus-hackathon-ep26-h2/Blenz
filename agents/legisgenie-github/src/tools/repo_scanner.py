"""Helpers shared by the SOC 2 tools: repository snapshots, file search and result format."""

from __future__ import annotations

import asyncio
import fnmatch
import re
import time
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from .github_client import GitHubClient

# File types worth reading when searching code for patterns.
CODE_EXT = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".java",
    ".kt",
    ".go",
    ".rb",
    ".php",
    ".cs",
    ".scala",
    ".rs",
    ".swift",
    ".yaml",
    ".yml",
    ".json",
    ".toml",
    ".ini",
    ".cfg",
    ".conf",
    ".properties",
    ".xml",
    ".gradle",
    ".tf",
    ".sh",
    ".env",
    ".sql",
    ".md",
    ".txt",
}
SKIP_DIRS = (
    "node_modules/",
    "vendor/",
    "dist/",
    "build/",
    ".venv/",
    "venv/",
    "__pycache__/",
    ".git/",
    "site-packages/",
    "target/",
    ".next/",
    "coverage/",
)
MAX_FILE_BYTES = 200_000
MAX_FILES_TO_READ = 400
CACHE_TTL_SECONDS = 600


@dataclass
class RepoSnapshot:
    owner: str
    repo: str
    info: dict
    default_branch: str
    tree: list[dict]  # blobs only: {"path", "size"}
    truncated: bool = False
    _text: dict[str, str | None] = field(default_factory=dict)

    @property
    def full_name(self) -> str:
        return f"{self.owner}/{self.repo}"

    @property
    def paths(self) -> list[str]:
        return [b["path"] for b in self.tree]

    def find(self, *globs: str) -> list[str]:
        """Paths matching any glob (case-insensitive), e.g. '.github/workflows/*.yml'."""
        out = []
        for p in self.paths:
            lp = p.lower()
            if any(fnmatch.fnmatch(lp, g.lower()) for g in globs):
                out.append(p)
        return out

    def has(self, *globs: str) -> bool:
        return bool(self.find(*globs))


_cache: dict[tuple[str, str], tuple[float, RepoSnapshot]] = {}


async def get_snapshot(gh: GitHubClient, owner: str, repo: str) -> RepoSnapshot:
    """Repo metadata + full file tree of the default branch (cached per worker for 10 min)."""
    key = (owner.lower(), repo.lower())
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < CACHE_TTL_SECONDS:
        return hit[1]
    info = await gh.get(f"/repos/{owner}/{repo}")
    branch = info.get("default_branch") or "main"
    tree_data = (
        await gh.get(
            f"/repos/{owner}/{repo}/git/trees/{branch}", {"recursive": "1"}, allow_404=True
        )
        or {}
    )
    blobs = [
        {"path": t["path"], "size": t.get("size", 0)}
        for t in tree_data.get("tree", [])
        if t.get("type") == "blob"
    ]
    snap = RepoSnapshot(owner, repo, info, branch, blobs, bool(tree_data.get("truncated")))
    _cache[key] = (time.time(), snap)
    return snap


async def read_files(
    gh: GitHubClient, snap: RepoSnapshot, paths: Iterable[str], concurrency: int = 8
) -> dict[str, str]:
    """Read several files (text only) with bounded concurrency; results cached on the snapshot."""
    sem = asyncio.Semaphore(concurrency)
    todo = [p for p in paths if p not in snap._text]

    async def one(p: str) -> None:
        async with sem:
            snap._text[p] = await gh.get_text(snap.owner, snap.repo, p, snap.default_branch)

    await asyncio.gather(*(one(p) for p in todo))
    return {p: snap._text[p] for p in paths if snap._text.get(p) is not None}


def candidate_code_files(
    snap: RepoSnapshot, extensions: set[str] | None = None, limit: int = MAX_FILES_TO_READ
) -> list[str]:
    exts = extensions or CODE_EXT
    files = []
    for b in snap.tree:
        p = b["path"]
        lp = p.lower()
        if any(s in f"/{lp}" or lp.startswith(s) for s in SKIP_DIRS):
            continue
        if b.get("size", 0) > MAX_FILE_BYTES:
            continue
        dot = lp.rfind(".")
        ext = lp[dot:] if dot != -1 else ""
        base = lp.rsplit("/", 1)[-1]
        if ext in exts or base in {"dockerfile", ".env"} or base.startswith(".env"):
            files.append(p)
    # Source directories first, tests and docs last.
    files.sort(key=lambda p: (("test" in p.lower()) + ("doc" in p.lower()), len(p)))
    return files[:limit]


async def search_code(
    gh: GitHubClient,
    snap: RepoSnapshot,
    patterns: dict[str, str],
    extensions: set[str] | None = None,
    max_hits_per_pattern: int = 10,
    flags: int = re.IGNORECASE,
) -> dict[str, list[dict]]:
    """Regex search across candidate files. Returns {pattern_name: [{path, line, text}]}."""
    compiled = {name: re.compile(rx, flags) for name, rx in patterns.items()}
    files = await read_files(gh, snap, candidate_code_files(snap, extensions))
    hits: dict[str, list[dict]] = {name: [] for name in patterns}
    for path, text in files.items():
        for i, line in enumerate(text.splitlines(), 1):
            for name, rx in compiled.items():
                if len(hits[name]) < max_hits_per_pattern and rx.search(line):
                    hits[name].append({"path": path, "line": i, "text": line.strip()[:200]})
    return hits


def result(
    check: str,
    control_ids: list[str],
    status: str,
    *,
    repo: str | None = None,
    summary: str = "",
    findings: list[str] | None = None,
    evidence: dict[str, Any] | None = None,
) -> dict:
    """Standard tool result.

    status: pass | fail | partial | not_applicable | error | manual
    """
    return {
        "check": check,
        "control_ids": control_ids,
        "repo": repo,
        "status": status,
        "summary": summary,
        "findings": findings or [],
        "evidence": evidence or {},
    }


def status_from(passed: int, total: int) -> str:
    if total == 0:
        return "not_applicable"
    if passed == total:
        return "pass"
    return "fail" if passed == 0 else "partial"
