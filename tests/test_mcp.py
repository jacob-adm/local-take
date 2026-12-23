# SPDX-License-Identifier: Apache-2.0
"""The MCP server: one session over stdio lines, read the way a client reads it."""
import io
import json
import unittest

import local_take
from local_take import mcp
from local_take.take import START_DISK, request
from fixtures import studio


class McpTest(unittest.TestCase):

    def session(self, s, *messages):
        lines = "".join((m if isinstance(m, str) else json.dumps(m)) + "\n" for m in messages)
        out = io.StringIO()
        self.assertEqual(mcp.serve(io.StringIO(lines), out, s), 0)
        return [json.loads(line) for line in out.getvalue().splitlines()]

    def call(self, s, name, arguments=None):
        (answer,) = self.session(s, {"jsonrpc": "2.0", "id": 7, "method": "tools/call",
                                     "params": {"name": name, "arguments": arguments or {}}})
        return answer["result"]

    def test_initialize_then_list(self):
        first, second = self.session(
            studio(self),
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2025-03-26"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        self.assertEqual(first["result"]["protocolVersion"], "2025-03-26")
        self.assertEqual(first["result"]["serverInfo"]["version"], local_take.__version__)
        self.assertEqual([t["name"] for t in second["result"]["tools"]],
                         ["take_check", "take_start", "take_status", "take_stop"])

    def test_status_carries_the_finished_take(self):
        s = studio(self)
        take = s.work(s.create(request("x", 256, 256, 9))["id"])
        result = self.call(s, "take_status")
        self.assertEqual((result["structuredContent"], result["isError"]), (take, False))

    def test_a_check_that_finds_no_room_is_a_result(self):
        result = self.call(studio(self, {"disk_free": START_DISK - 1}), "take_check")
        self.assertEqual((result["structuredContent"]["exit"], result["isError"]), (1, False))

    def test_arguments_that_cannot_be_used(self):
        s = studio(self)
        for name, arguments, text in (
                ("take_start", {}, "argument prompt: required"),
                ("take_start", {"prompt": "x", "output": "/tmp/x"}, "argument output: unknown"),
                ("take_start", {"prompt": "x", "width": "768"},
                 "width: a multiple of 64 from 256 to 1920 is required"),
                ("take_status", {}, "id: there are no takes yet"),
                ("take_stop", {"id": "../x"}, "id: not the id of a take")):
            with self.subTest(name=name, arguments=arguments):
                self.assertEqual(self.call(s, name, arguments),
                                 {"content": [{"type": "text", "text": text}], "isError": True})

    def test_protocol_errors(self):
        answers = self.session(
            studio(self), "{not json", {"jsonrpc": "2.0", "id": 1, "method": "resources/list"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "other"}},
            {"jsonrpc": "2.0", "id": 3, "method": "ping"}, [1, 2])
        self.assertEqual([a.get("error", {}).get("code") for a in answers],
                         [-32700, -32601, -32602, None, -32600])


if __name__ == "__main__":
    unittest.main()
