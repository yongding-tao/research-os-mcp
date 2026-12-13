import json
from pathlib import Path
import unittest

from pydantic import ValidationError

from research_os_mcp import build_server, remote
from research_os_mcp.schema import Commit


class Toolkit(unittest.IsolatedAsyncioTestCase):
    async def test_registry(self):
        calls = []

        async def dispatch(name, args, ctx):
            calls.append((name, args))
            return {"ok": True}

        server = build_server(dispatch)
        tools = await server.list_tools()
        self.assertEqual(
            {t.name for t in tools},
            {
                "list_projects",
                "get_context",
                "get_events",
                "get_record",
                "get_stage",
                "search_records",
                "commit_changes",
                "upload_attachment",
                "list_attachments",
                "get_attachment",
            },
        )
        for tool in tools:
            self.assertEqual(
                tool.annotations.readOnlyHint,
                tool.name not in ("commit_changes", "upload_attachment"),
            )
        example = Path(__file__).resolve().parents[1].joinpath("README.md").read_text()
        examples = [
            json.loads(block.split("\n```")[0])
            for block in example.split("```json\n")[1:]
        ]
        self.assertEqual(len(examples), 3)
        for payload in examples:
            await server.call_tool("commit_changes", payload)
        self.assertEqual(calls, [("commit_changes", payload) for payload in examples])

    def test_version_required(self):
        with self.assertRaises(ValidationError):
            Commit.model_validate(
                {
                    "request_id": "new",
                    "changes": [
                        {"op": "stage.update", "id": "s", "data": {"title": "Revision"}}
                    ],
                }
            )

    def test_reject_insecure_endpoints(self):
        for endpoint in (
            "http://host",
            "https://name@host",
            "https://host/?key=example",
        ):
            with self.assertRaises(ValueError):
                remote(endpoint, "example")
