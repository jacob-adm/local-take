# SPDX-License-Identifier: Apache-2.0
"""MCP server over stdio (JSON-RPC 2.0, one message per line).

A take runs for minutes, longer than clients wait for one call, so starting a take and reading
its state are separate tools. Each returns the same video-take/1 object as the command.
"""
import json

from . import __version__
from .take import TakeError, request

PROTOCOL_VERSIONS = ("2025-06-18", "2025-03-26", "2024-11-05")

_ID = {"type": "string", "description": "The id of a take, as take_start returned it."}


def _tool(name, description, properties=None, required=()):
    return {"name": name, "description": description, "inputSchema": {
        "type": "object", "properties": properties or {}, "required": list(required),
        "additionalProperties": False}}


TOOLS = [
    _tool("take_check",
          "Report whether a video take could start on this Mac now: free disk, available memory, "
          "swap in use, and in errors every reason it could not. Starts nothing."),
    _tool("take_start",
          "Start one short video clip with sound from a text prompt, made by a local model, and "
          "return at once. It runs for minutes: read take_status until state is no longer running. "
          "Make a small take first (the defaults) and look at its stills before a large one. A take "
          "that does not fit the machine is refused, with the reasons in errors.",
          {"prompt": {"type": "string", "description": "The shot in words: place, light, lens, one "
                      "simple action, one camera move, sounds."},
           "width": {"type": "integer", "default": 768, "description": "A multiple of 64, 256 to 1920."},
           "height": {"type": "integer", "default": 448, "description": "A multiple of 64, 256 to 1920."},
           "frames": {"type": "integer", "default": 49,
                      "description": "A multiple of 8 plus 1, 9 to 241, at 24 a second."},
           "seed": {"type": "integer", "default": 1, "description": "Another seed gives another take."},
           "image": {"type": "string", "description": "Path of a still to start from."}},
          ["prompt"]),
    _tool("take_status",
          "Read one take, by default the newest: its state, the paths of the clip and of an image "
          "with stills from it, the time it took and the lowest free disk. Nobody has judged the "
          "clip: look at the stills, and ask a person about the sound.", {"id": _ID}),
    _tool("take_stop", "Ask a running take to stop. Only that take is stopped.", {"id": _ID}, ["id"]),
]


def call(studio, name, given):
    """The MCP result of one tool call."""
    schema = next(t for t in TOOLS if t["name"] == name)["inputSchema"]
    try:
        if not isinstance(given, dict):
            raise TakeError("arguments: an object is required")
        for key in given:
            if key not in schema["properties"]:
                raise TakeError("argument %s: unknown" % key)
        for key in schema["required"]:
            if key not in given:
                raise TakeError("argument %s: required" % key)
        if name == "take_check":
            result = studio.check()
        elif name == "take_start":
            result = studio.start(request(**given))
        elif name == "take_status":
            result = studio.status(given.get("id"))
        else:
            result = studio.stop(given["id"])
    except TakeError as exc:
        return {"content": [{"type": "text", "text": str(exc)}], "isError": True}
    return {"content": [{"type": "text", "text": json.dumps(result)}],
            "structuredContent": result, "isError": result["exit"] == 2}


def handle(studio, message):
    """The response to one JSON-RPC message, or None if it needs none."""
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
        return _error(None, -32600, "not a JSON-RPC 2.0 message")
    if "id" not in message:
        return None  # a notification
    ident, method, params = message["id"], message.get("method"), message.get("params") or {}
    if not isinstance(params, dict):
        return _error(ident, -32602, "params: an object is required")
    if method == "initialize":
        asked = params.get("protocolVersion")
        return _result(ident, {
            "protocolVersion": asked if asked in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[0],
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "local-take", "version": __version__}})
    if method == "ping":
        return _result(ident, {})
    if method == "tools/list":
        return _result(ident, {"tools": TOOLS})
    if method == "tools/call":
        name = params.get("name")
        if name not in [t["name"] for t in TOOLS]:
            return _error(ident, -32602, "unknown tool: %r" % (name,))
        return _result(ident, call(studio, name, params.get("arguments") or {}))
    return _error(ident, -32601, "method not found: %r" % (method,))


def _result(ident, result):
    return {"jsonrpc": "2.0", "id": ident, "result": result}


def _error(ident, code, message):
    return {"jsonrpc": "2.0", "id": ident, "error": {"code": code, "message": message}}


def serve(stdin, stdout, studio):
    """Answer messages from STDIN on STDOUT until STDIN ends."""
    for raw in stdin:
        if not raw.strip():
            continue
        try:
            message = json.loads(raw)
        except ValueError:
            response = _error(None, -32700, "not JSON")
        else:
            response = handle(studio, message)
        if response is not None:
            stdout.write(json.dumps(response) + "\n")
            stdout.flush()
    return 0
