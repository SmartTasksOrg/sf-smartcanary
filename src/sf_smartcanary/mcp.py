"""Minimal MCP (Model Context Protocol) stdio server exposing SmartCanary as a tool, standard library only.

Handles JSON-RPC 2.0 over stdio for: initialize, tools/list, tools/call. The one tool, `lattice_scan`, scores a
basis (a 2D integer array) for exploitable structure. Run as: `sf_smartcanary-mcp` (or `python -m sf_smartcanary.mcp`).
"""
from __future__ import annotations

import json
import sys

from ._version import __version__
from .detector import scan

TOOLS = [{
    "name": "lattice_scan",
    "description": "Score a lattice basis for exploitable structure (a weakness canary; not a break, and a "
                   "passing score is not a proof of security). Returns a weakness score, verdict, and signals.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "basis": {"type": "array", "items": {"type": "array", "items": {"type": "integer"}},
                      "description": "The lattice basis as a 2D integer array (rows = basis vectors)."},
            "bkz_block": {"type": "integer", "default": 10}},
        "required": ["basis"]},
}]


def _result(id_, result):
    return {"jsonrpc": "2.0", "id": id_, "result": result}


def _error(id_, code, message):
    return {"jsonrpc": "2.0", "id": id_, "error": {"code": code, "message": message}}


def handle(req):
    m = req.get("method")
    id_ = req.get("id")
    if m == "initialize":
        return _result(id_, {"protocolVersion": "2024-11-05",
                             "capabilities": {"tools": {}},
                             "serverInfo": {"name": "sf_smartcanary", "version": __version__}})
    if m == "tools/list":
        return _result(id_, {"tools": TOOLS})
    if m == "tools/call":
        params = req.get("params", {})
        if params.get("name") != "lattice_scan":
            return _error(id_, -32601, f"unknown tool {params.get('name')}")
        args = params.get("arguments", {})
        try:
            rep = scan(args["basis"], bkz_block=int(args.get("bkz_block", 10)))
            text = json.dumps(rep.to_dict(), indent=2)
            return _result(id_, {"content": [{"type": "text", "text": text}], "isError": rep.flagged})
        except Exception as e:  # pragma: no cover
            return _error(id_, -32000, f"scan failed: {e}")
    if m in ("notifications/initialized", "initialized"):
        return None
    return _error(id_, -32601, f"method not found: {m}")


def main(argv=None):
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        resp = handle(req)
        if resp is not None:
            sys.stdout.write(json.dumps(resp) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
