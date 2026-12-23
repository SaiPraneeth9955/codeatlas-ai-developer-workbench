"""Local stdio tools for controlled source and recorded verification."""

from mcp.server.fastmcp import FastMCP

from .index import REPOSITORIES, snapshot
from .retrieval import Method, cite, search
from .state import Store
from .workflows import get_prompt, prompt_list

server = FastMCP("CodeAtlas")


@server.tool()
def list_repositories() -> dict:
    """List the controlled repository IDs and their indexed revisions."""
    return {
        "repositories": [{"id": repo, "revision": snapshot(repo).revision} for repo in REPOSITORIES]
    }


@server.tool()
def search_code(repository: str, query: str, method: Method = "lexical", limit: int = 5) -> dict:
    """Search source with exact repository, revision and line provenance."""
    if not query.strip() or len(query) > 1200 or not 1 <= limit <= 15:
        raise ValueError("Query or result limit is outside the supported bounds")
    index = snapshot(repository)
    return {
        "hits": [
            {**cite(index, item), "text": item.text} for item in search(index, query, method, limit)
        ]
    }


@server.tool()
def get_symbol_context(repository: str, symbol: str) -> dict:
    """Find exact or qualified symbol names in a controlled snapshot."""
    if not 1 <= len(symbol) <= 240:
        raise ValueError("Invalid symbol")
    index = snapshot(repository)
    return {
        "symbols": [
            {**cite(index, item), "text": item.text}
            for item in index.chunks
            if item.symbol == symbol or (item.symbol or "").endswith("." + symbol)
        ][:20]
    }


@server.tool()
def get_dependency_context(repository: str, path: str) -> dict:
    """Return explicit static relationships for an indexed file."""
    from dataclasses import asdict

    index = snapshot(repository)
    if not any(item.path == path for item in index.files):
        raise ValueError("Path is outside the indexed snapshot")
    return {
        "relationships": [
            asdict(edge) for edge in index.edges if path in {edge.source, edge.target}
        ]
    }


@server.tool()
def list_prompt_templates() -> dict:
    """List available immutable template revisions."""
    return {
        "templates": [
            {key: item[key] for key in ("id", "name", "category", "version")}
            for item in prompt_list(Store())
        ]
    }


@server.tool()
def get_prompt_template(template_id: str) -> dict:
    """Read one exact template revision."""
    return get_prompt(Store(), template_id)


@server.tool()
def get_verification_evidence(patch_id: str) -> dict:
    """Read independent checks and the reviewer decision for a candidate."""
    patch = Store().find("patch", patch_id)
    return {
        key: patch[key]
        for key in (
            "id",
            "repo",
            "base",
            "digest",
            "verification",
            "decision",
        )
    }


if __name__ == "__main__":
    server.run(transport="stdio")
