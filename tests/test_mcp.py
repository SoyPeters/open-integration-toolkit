"""Optional end-to-end MCP tests; CI installs the extra explicitly."""
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

from open_integration_toolkit import ConsentEvent, ConsentStore
from open_integration_toolkit.mcp_server import create_server

HAS_MCP = importlib.util.find_spec("mcp") is not None


@unittest.skipUnless(HAS_MCP, "install the optional MCP extra")
class MCPTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="oit test # ")
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "consent.sqlite"
        self.store = ConsentStore(self.path)

    async def test_read_only_scoped_tool(self):
        from mcp import Client

        server = create_server(self.path, subject="demo", scope="email")
        self.store.apply(ConsentEvent("other", "other", "email", 1, True))
        self.store.apply(ConsentEvent("sms", "demo", "sms", 1, True))
        async with Client(server) as client:
            tools = (await client.list_tools()).tools
            self.assertEqual([tool.name for tool in tools], ["check_consent"])
            self.assertFalse(tools[0].input_schema.get("properties"))
            result = await client.call_tool("check_consent", {})
            self.assertFalse(result.is_error)
            self.assertEqual(result.structured_content, {"granted": False, "available": True})
            self.store.apply(ConsentEvent("grant", "demo", "email", 1, True))
            result = await client.call_tool("check_consent", {})
            self.assertEqual(result.structured_content, {"granted": True, "available": True})
            self.store.apply(ConsentEvent("revoke", "demo", "email", 2, False))
            result = await client.call_tool("check_consent", {})
            self.assertEqual(result.structured_content, {"granted": False, "available": True})
            self.assertFalse(self.store.is_granted("demo", "email"))

    async def test_unavailable_database_denies(self):
        from mcp import Client

        server = create_server(self.path, subject="demo", scope="email")
        self.path.unlink()
        async with Client(server) as client:
            result = await client.call_tool("check_consent", {})
            self.assertEqual(result.structured_content, {"granted": False, "available": False})
        self.assertFalse(self.path.exists())

    async def test_missing_db_rejected(self):
        with self.assertRaises(FileNotFoundError):
            create_server(self.path.with_name("missing.sqlite"), subject="demo", scope="email")

    async def test_invalid_configuration(self):
        with self.assertRaises(ValueError):
            create_server(self.path, subject="", scope="email")

    async def test_stdio_transport(self):
        from mcp import Client, StdioServerParameters

        self.store.apply(ConsentEvent("grant", "demo", "email", 1, True))
        params = StdioServerParameters(
            command=sys.executable,
            args=["-m", "open_integration_toolkit.mcp_server"],
            env={"OIT_CONSENT_DB": str(self.path), "OIT_SUBJECT": "demo",
                 "OIT_SCOPE": "email"},
        )
        async with Client(params) as client:
            result = await client.call_tool("check_consent", {})
            self.assertFalse(result.is_error)
            self.assertEqual(result.structured_content, {"granted": True, "available": True})


if __name__ == "__main__":
    unittest.main()
