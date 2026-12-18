"""GitHub REST + GraphQL wrapper: push, branch, issue — force-reset on undo (demo repo only)."""

import base64

import httpx
from fastmcp import FastMCP

from ..config import settings
from ..effects import ABSENT, Call, EffectSpec, UndoPlan

mcp = FastMCP("github")
READS = {"get_branch_sha", "get_issue"}

_API = "https://api.github.com"
_client: httpx.AsyncClient | None = None


def configured() -> bool:
    return bool(settings.github_token and settings.github_repo)


def _headers(token: str | None = None) -> dict[str, str]:
    return {
        "Authorization": f"Bearer {token or settings.github_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def _http() -> httpx.AsyncClient:
    global _client
    if _client is None:
        _client = httpx.AsyncClient(base_url=_API, headers=_headers(), timeout=30.0)
    return _client


def _repo() -> str:
    return settings.github_repo


def _branch(branch: str | None) -> str:
    return branch or settings.github_branch


@mcp.tool
async def get_branch_sha(branch: str) -> dict:
    """HEAD commit SHA of a branch, or ABSENT if the ref is gone."""
    r = await _http().get(f"/repos/{_repo()}/git/ref/heads/{branch}")
    if r.status_code in (404, 410):
        return ABSENT
    r.raise_for_status()
    return {"exists": True, "sha": r.json()["object"]["sha"]}


@mcp.tool
async def get_issue(number: int) -> dict:
    """Issue state + title, or ABSENT if deleted / not found."""
    r = await _http().get(f"/repos/{_repo()}/issues/{number}")
    if r.status_code in (404, 410):
        return ABSENT
    r.raise_for_status()
    data = r.json()
    return {"exists": True, "state": data["state"], "title": data["title"]}


@mcp.tool
async def push_file(path: str, content: str, message: str, branch: str | None = None) -> dict:
    """Create or update a file via the Contents API; returns the new commit SHA."""
    br = _branch(branch)
    encoded = base64.b64encode(content.encode()).decode()
    body: dict = {"message": message, "content": encoded, "branch": br}
    existing = await _http().get(f"/repos/{_repo()}/contents/{path}", params={"ref": br})
    if existing.status_code == 200:
        body["sha"] = existing.json()["sha"]
    elif existing.status_code != 404:
        existing.raise_for_status()
    r = await _http().put(f"/repos/{_repo()}/contents/{path}", json=body)
    r.raise_for_status()
    data = r.json()
    return {
        "branch": br,
        "path": path,
        "commit_sha": data["commit"]["sha"],
        "url": data["content"]["html_url"],
    }


@mcp.tool
async def create_branch(branch: str, from_branch: str | None = None) -> dict:
    """Create refs/heads/{branch} from from_branch (default: GITHUB_BRANCH) HEAD."""
    src = _branch(from_branch)
    head = await get_branch_sha(src)
    if not head.get("exists"):
        raise ValueError(f"Source branch not found: {src}")
    r = await _http().post(
        f"/repos/{_repo()}/git/refs",
        json={"ref": f"refs/heads/{branch}", "sha": head["sha"]},
    )
    r.raise_for_status()
    return {"branch": branch, "sha": head["sha"]}


@mcp.tool
async def open_issue(title: str, body: str = "") -> dict:
    """Open an issue on the configured repo."""
    r = await _http().post(f"/repos/{_repo()}/issues", json={"title": title, "body": body})
    r.raise_for_status()
    data = r.json()
    return {
        "number": data["number"],
        "node_id": data["node_id"],
        "title": data["title"],
        "url": data["html_url"],
    }


@mcp.tool
async def reset_branch(branch: str, sha: str) -> dict:
    """Force-move a branch ref to sha (undo-side; demo repo only)."""
    r = await _http().patch(
        f"/repos/{_repo()}/git/refs/heads/{branch}",
        json={"sha": sha, "force": True},
    )
    r.raise_for_status()
    return {"branch": branch, "sha": sha}


@mcp.tool
async def delete_branch(branch: str) -> dict:
    """Delete a branch ref. Refuses to delete the default branch."""
    if branch == settings.github_branch:
        raise ValueError(f"Refusing to delete default branch {branch!r}")
    r = await _http().delete(f"/repos/{_repo()}/git/refs/heads/{branch}")
    r.raise_for_status()
    return {"deleted": branch}


@mcp.tool
async def delete_issue(node_id: str) -> dict:
    """Hard-delete an issue via GraphQL (needs github_admin_token)."""
    token = settings.github_admin_token or settings.github_token
    query = "mutation($id:ID!){ deleteIssue(input:{issueId:$id}) { clientMutationId } }"
    r = await _http().post(
        "/graphql",
        headers=_headers(token),
        json={"query": query, "variables": {"id": node_id}},
    )
    r.raise_for_status()
    payload = r.json()
    if payload.get("errors"):
        raise RuntimeError(payload["errors"])
    return {"deleted": node_id}


@mcp.tool
async def close_issue(number: int) -> dict:
    """Close an issue (amber undo when admin delete is unavailable)."""
    r = await _http().patch(f"/repos/{_repo()}/issues/{number}", json={"state": "closed"})
    r.raise_for_status()
    return {"number": number, "state": "closed"}


def _push_file(a: dict, r: dict, before: dict) -> UndoPlan:
    br = r["branch"]
    return UndoPlan(
        title=f"Push {r['path']} → {br}",
        colour="green",
        undo=Call("reset_branch", {"branch": br, "sha": before["sha"]}),
        undo_label=f"Reset {br} to {before['sha'][:7]}",
        read=Call("get_branch_sha", {"branch": br}),
    )


def _create_branch(a: dict, r: dict, _b) -> UndoPlan:
    return UndoPlan(
        title=f"Create branch {r['branch']}",
        colour="green",
        undo=Call("delete_branch", {"branch": r["branch"]}),
        undo_label=f"Delete branch {r['branch']}",
        read=Call("get_branch_sha", {"branch": r["branch"]}),
        expect=ABSENT,
    )


def _open_issue(a: dict, r: dict, _b) -> UndoPlan:
    n, title, node_id = r["number"], r["title"], r["node_id"]
    if settings.github_admin_token:
        return UndoPlan(
            title=f"Open issue #{n}: {title}",
            colour="green",
            undo=Call("delete_issue", {"node_id": node_id}),
            undo_label=f"Delete issue #{n}",
            read=Call("get_issue", {"number": n}),
            expect=ABSENT,
        )
    return UndoPlan(
        title=f"Open issue #{n}: {title}",
        colour="amber",
        undo=Call("close_issue", {"number": n}),
        undo_label=f"Close issue #{n}",
        read=Call("get_issue", {"number": n}),
        expect={"exists": True, "state": "closed", "title": title},
        note="Closed issue (admin token needed to hard-delete)",
    )


EFFECTS = {
    "push_file": EffectSpec(
        plan=_push_file,
        read_before=lambda a: Call("get_branch_sha", {"branch": a.get("branch") or settings.github_branch}),
    ),
    "create_branch": EffectSpec(plan=_create_branch),
    "open_issue": EffectSpec(plan=_open_issue),
}
