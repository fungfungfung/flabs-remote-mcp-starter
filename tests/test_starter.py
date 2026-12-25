"""Stdlib-only unit tests for flabs-remote-mcp-starter (no FastAPI import needed if absent)."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestMcpStarter(unittest.TestCase):
    def test_server_json_valid(self) -> None:
        data = json.loads((ROOT / "server.json").read_text(encoding="utf-8"))
        self.assertEqual(data["version_detail"]["version"], "1.0.0")
        self.assertTrue(data["remotes"][0]["url"].endswith("/mcp"))

    def test_handler_if_fastapi_installed(self) -> None:
        try:
            import sys
            sys.path.insert(0, str(ROOT))
            from api.index import check_rate_limit, handle_mcp_request
        except ModuleNotFoundError:
            self.skipTest("fastapi not installed in this environment")
            return
        init_res = handle_mcp_request({"jsonrpc": "2.0", "id": 1, "method": "initialize"})
        self.assertEqual(init_res["result"]["serverInfo"]["name"], "flabs-remote-mcp-starter")
        tl = handle_mcp_request({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        tools = tl["result"]["tools"]
        self.assertEqual(len(tools), 2)
        for t in tools:
            self.assertTrue(t["annotations"]["readOnlyHint"])
        c1 = handle_mcp_request({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "word_stats", "arguments": {"text": "hello mcp world"}}})
        self.assertEqual(json.loads(c1["result"]["content"][0]["text"])["words"], 3)
        c2 = handle_mcp_request({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "json_minify", "arguments": {"raw_json": "{ \"a\": 1, \"b\": 2 }"}}})
        self.assertEqual(json.loads(c2["result"]["content"][0]["text"])["minified"], '{"a":1,"b":2}')
        self.assertTrue(check_rate_limit("127.0.0.1-test", now=100.0))


if __name__ == "__main__":
    unittest.main()
