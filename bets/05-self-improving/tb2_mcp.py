#!/usr/bin/env python3
"""The agent under test's only tool: a shell inside its own task container. A minimal MCP server on stdio.

    tb2_mcp.py RUN
"""
import json, sys

from tb2_host import agent_sh

TOOL = {"name": "shell", "description": "Run a bash command in the task's container and return its output. Each call is a "
        "new shell (no state but the files), and may take at most 5 minutes.",
        "inputSchema": {"type": "object", "properties": {"command": {"type": "string"}}, "required": ["command"]}}

for line in sys.stdin:
    m = json.loads(line)
    if "id" not in m:
        continue
    r = {"jsonrpc": "2.0", "id": m["id"]}
    if m["method"] == "initialize":
        r["result"] = {"protocolVersion": m["params"]["protocolVersion"], "capabilities": {"tools": {}},
                       "serverInfo": {"name": "box", "version": "1"}}
    elif m["method"] == "tools/list":
        r["result"] = {"tools": [TOOL]}
    elif m["method"] == "tools/call":
        out, code = agent_sh(sys.argv[1], m["params"]["arguments"].get("command", ""))
        r["result"] = {"content": [{"type": "text", "text": f"{out}\n[exit {code}]"}]}
    elif m["method"] == "ping":
        r["result"] = {}
    else:
        r["error"] = {"code": -32601, "message": "no such method"}
    print(json.dumps(r), flush=True)
