"""Minimal, production-ready FastAPI + Vercel Streamable HTTP MCP Server Starter (MIT)."""
from __future__ import annotations

import json
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

SERVER_INFO = {"name": "flabs-remote-mcp-starter", "version": "1.0.0"}
_RATE_WINDOW_SEC = 3600
_RATE_MAX_CALLS = 60
_ip_hits: dict[str, deque[float]] = defaultdict(deque)

TOOLS: list[dict[str, Any]] = [
    {
        "name": "word_stats",
        "description": "Count words, characters, lines, and estimated LLM tokens for any text snippet (read-only).",
        "inputSchema": {
            "type": "object",
            "properties": {"text": {"type": "string", "description": "Text to analyze."}},
            "required": ["text"],
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
    },
    {
        "name": "json_minify",
        "description": "Validate and minify a JSON string to save prompt tokens (read-only).",
        "inputSchema": {
            "type": "object",
            "properties": {"raw_json": {"type": "string", "description": "Valid JSON string."}},
            "required": ["raw_json"],
        },
        "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": False},
    },
]


def check_rate_limit(client_ip: str, now: float | None = None) -> bool:
    ts = now if now is not None else time.monotonic()
    q = _ip_hits[client_ip]
    while q and ts - q[0] > _RATE_WINDOW_SEC:
        q.popleft()
    if len(q) >= _RATE_MAX_CALLS:
        return False
    q.append(ts)
    return True


def execute_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    if name == "word_stats":
        text = str(args.get("text", ""))
        return {
            "words": len(text.split()),
            "chars": len(text),
            "lines": len(text.splitlines()) if text else 0,
            "estimatedTokens": max(1, round(len(text) / 4)) if text else 0,
        }
    if name == "json_minify":
        parsed = json.loads(str(args.get("raw_json", "")))
        compact = json.dumps(parsed, separators=(",", ":"), ensure_ascii=False)
        return {"minified": compact, "bytes": len(compact.encode("utf-8"))}
    raise ValueError(f"Unknown tool: {name}")


def handle_mcp_request(payload: dict[str, Any]) -> dict[str, Any] | None:
    method = payload.get("method")
    req_id = payload.get("id")
    if method == "notifications/initialized":
        return None
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2025-03-26",
                "capabilities": {"tools": {}},
                "serverInfo": SERVER_INFO,
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        params = payload.get("params") or {}
        try:
            data = execute_tool(str(params.get("name", "")), dict(params.get("arguments") or {}))
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}]},
            }
        except Exception as exc:
            return {"jsonrpc": "2.0", "id": req_id, "result": {"isError": True, "content": [{"type": "text", "text": str(exc)}]}}
    return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": f"Method not found: {method}"}}


app = FastAPI(title="F Labs Remote MCP Starter", version="1.0.0")
_SERVER_JSON = Path(__file__).resolve().parent.parent / "server.json"


@app.get("/health")
async def health() -> dict[str, Any]:
    return {"status": "ok", "serverInfo": SERVER_INFO}


@app.get("/server.json")
async def server_json() -> JSONResponse:
    return JSONResponse(json.loads(_SERVER_JSON.read_text(encoding="utf-8")))


@app.get("/.well-known/mcp.json")
async def well_known_mcp() -> dict[str, Any]:
    return {"name": SERVER_INFO["name"], "version": SERVER_INFO["version"], "transport": "streamable-http", "endpoint": "/mcp", "tools": [t["name"] for t in TOOLS]}


@app.post("/mcp")
async def mcp_endpoint(request: Request) -> Response:
    ip = (request.headers.get("x-forwarded-for", "").split(",")[0].strip()) or (request.client.host if request.client else "unknown")
    if not check_rate_limit(ip):
        return JSONResponse({"jsonrpc": "2.0", "id": None, "error": {"code": -32000, "message": "Rate limit exceeded"}}, status_code=429)
    res = handle_mcp_request(await request.json())
    return Response(status_code=202) if res is None else JSONResponse(res, status_code=200)
