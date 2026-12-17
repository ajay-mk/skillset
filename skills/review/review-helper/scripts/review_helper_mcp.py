#!/usr/bin/env python3
"""MCP Apps server for review-helper.

Serves the interactive review-helper UI as a `ui://` MCP App resource so users
can ask questions directly from hunks, files, summary bullets, review comments,
or checks back into the active conversation (AGY, Claude Desktop, T3 Code, etc.).
"""
import asyncio
import json
import pathlib
import re
from typing import Any

import mcp.types as types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

APP_URI = "ui://review-helper/app.html"
ASSETS = pathlib.Path(__file__).resolve().parent.parent / "assets"
TEMPLATE = ASSETS / "template.html"
BRIDGE = ASSETS / "mcp-ext-apps.bundle.js"
RESOURCE_META: dict[str, Any] = {
    "ui": {
        "prefersBorder": False,
        "permissions": {"clipboardWrite": {}},
    }
}

server = Server("review-helper")
_opened_paths: list[pathlib.Path] = []


def _record_opened(path: pathlib.Path) -> None:
    resolved = path.expanduser().resolve()
    if resolved in _opened_paths:
        _opened_paths.remove(resolved)
    _opened_paths.insert(0, resolved)
    del _opened_paths[20:]


def _client_supports_ui() -> bool:
    try:
        caps = server.request_context.session.client_params.capabilities
    except Exception:
        return False
    if not caps:
        return False
    raw = caps.model_dump(by_alias=True)
    for container in (raw.get("extensions"), raw.get("experimental")):
        if isinstance(container, dict) and "io.modelcontextprotocol/ui" in container:
            return True
    return False


def _read_snapshot(raw_path: str, *, require_opened: bool = False) -> tuple[pathlib.Path, dict[str, Any]]:
    p = pathlib.Path(raw_path).expanduser().resolve()
    if require_opened and p not in _opened_paths:
        raise PermissionError(f"Snapshot was not opened in this session: {p}")
    if not p.is_file():
        raise FileNotFoundError(f"Snapshot not found: {p}")
    if p.suffix != ".json":
        raise ValueError(f"Expected a .json snapshot file: {p}")
    data = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("files"), list):
        raise ValueError(f"Not a valid review-helper snapshot: {p}")
    if not require_opened:
        _record_opened(p)
    return p, data


def _render_app_html() -> str:
    html = TEMPLATE.read_text(encoding="utf-8")
    bridge = re.sub(r"</script", r"<\\/script", BRIDGE.read_text(encoding="utf-8"), flags=re.I)
    return html.replace("/*__MCP_APP_BRIDGE__*/", bridge, 1)


@server.list_resources()
async def list_resources() -> list[types.Resource]:
    return [
        types.Resource(
            uri=APP_URI,
            name="Review Helper",
            title="Review Helper",
            description="Interactive diff walkthrough and Q&A view for review-helper snapshots.",
            mimeType="text/html;profile=mcp-app",
            _meta=RESOURCE_META,
        )
    ]


async def _handle_read_resource(req: types.ReadResourceRequest) -> types.ServerResult:
    uri = str(req.params.uri)
    if uri != APP_URI:
        raise ValueError(f"Unknown resource URI: {uri}")
    return types.ServerResult(
        types.ReadResourceResult(
            contents=[
                types.TextResourceContents(
                    uri=req.params.uri,
                    mimeType="text/html;profile=mcp-app",
                    text=_render_app_html(),
                    _meta=RESOURCE_META,
                )
            ]
        )
    )


server.request_handlers[types.ReadResourceRequest] = _handle_read_resource


@server.list_tools()
async def list_tools() -> list[types.Tool]:
    tools = [
        types.Tool(
            name="open_review_page",
            title="Open Review Helper",
            description=(
                "Open a review-helper snapshot (.snapshot.json) in the interactive Review Helper UI "
                "so the user can browse annotated diffs and ask questions directly from hunks or sections. "
                "Omit snapshot_path to reopen the most recently opened snapshot in this session."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "snapshot_path": {
                        "type": "string",
                        "description": "Absolute path to a review-helper .snapshot.json file.",
                    }
                },
            },
            _meta={
                "ui": {"resourceUri": APP_URI},
                "ui/resourceUri": APP_URI,
                "com.google.antigravity/ui": {
                    "entrypoints": [
                        {"type": "aux_pane", "title": "Review Helper"},
                    ]
                },
            },
        ),
    ]
    if _client_supports_ui():
        tools.append(
            types.Tool(
                name="get_snapshot",
                title="Load snapshot JSON",
                description="App-only tool that returns the full snapshot JSON for an opened path.",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "snapshot_path": {"type": "string"},
                    },
                    "required": ["snapshot_path"],
                },
                _meta={"ui": {"visibility": ["app"]}},
            )
        )
    return tools


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]):
    if name == "open_review_page":
        raw_path = (arguments or {}).get("snapshot_path") or ""
        if not raw_path:
            if not _opened_paths:
                msg = "No review-helper snapshot opened yet. Pass snapshot_path to open one."
                return ([types.TextContent(type="text", text=msg)], {"snapshot_path": ""})
            raw_path = str(_opened_paths[0])
        p, snap = _read_snapshot(raw_path, require_opened=False)
        title = snap.get("title") or p.name
        nfiles = len(snap.get("files", []))
        if _client_supports_ui():
            summary = f"Opened review-helper snapshot: {title} ({nfiles} files) — {p}"
        else:
            summary = (
                f"Loaded snapshot metadata for {title} ({nfiles} files) — {p}. "
                "This client did not advertise MCP Apps UI support (io.modelcontextprotocol/ui); "
                "open the standalone HTML page built with review_helper.py build instead."
            )
        structured = {
            "snapshot_path": str(p),
            "title": title,
            "repo": snap.get("repo", ""),
            "branch": snap.get("branch", ""),
            "files": nfiles,
            "ui_supported": _client_supports_ui(),
        }
        return ([types.TextContent(type="text", text=summary)], structured)

    if name == "get_snapshot":
        raw_path = (arguments or {}).get("snapshot_path") or ""
        if not raw_path:
            raise ValueError("snapshot_path is required")
        p, snap = _read_snapshot(raw_path, require_opened=True)
        return (
            [types.TextContent(type="text", text=f"Loaded {p.name}")],
            {"snapshot_path": str(p), "snapshot": snap},
        )

    raise ValueError(f"Unknown tool: {name}")


async def _main() -> None:
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


if __name__ == "__main__":
    asyncio.run(_main())
