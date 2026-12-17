import json
import os
import shutil
import unittest


@unittest.skipUnless(
    shutil.which("musecli-mcp") and __import__("importlib").util.find_spec("mcp"),
    "install the mcp extra",
)
class TestMCP(unittest.IsolatedAsyncioTestCase):
    async def test_stdio(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client

        cfg = StdioServerParameters(
            command="musecli-mcp", env=dict(os.environ, MUSECLI_ALLOW_GENERATION="0")
        )
        async with stdio_client(cfg) as (r, w), ClientSession(r, w) as c:
            await c.initialize()
            self.assertEqual(
                {t.name for t in (await c.list_tools()).tools},
                {"probe", "plan", "status"},
            )
            reply = await c.call_tool(
                "plan",
                {
                    "spec": {
                        "name": "demo",
                        "shots": [{"id": "one", "type": "image", "prompt": "Moon"}],
                    }
                },
            )
            self.assertFalse(reply.isError)
            self.assertFalse(json.loads(reply.content[0].text)["send"])
