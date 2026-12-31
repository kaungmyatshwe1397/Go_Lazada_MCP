import json
from pathlib import Path
from contextlib import contextmanager
from uuid import uuid4
import shutil
import tomllib
import unittest

from setup_client import CLIENTS, NAME, install


@contextmanager
def temporary_project():
    path = Path.cwd() / f"setup-test-{uuid4().hex}"
    path.mkdir()
    try:
        yield path
    finally:
        shutil.rmtree(path)


class SetupTests(unittest.TestCase):
    def test_install_merge_and_repeat(self):
        for client, (_, relative) in CLIENTS.items():
            for existing in (False, True):
                with self.subTest(client=client, existing=existing), temporary_project() as d:
                    root = Path(d).resolve() / "project with spaces"
                    root.mkdir()
                    target = root / relative
                    toml = target.suffix == ".toml"
                    if existing:
                        target.parent.mkdir(exist_ok=True)
                        target.write_text(
                            '# keep\nother = true\n[mcp_servers.sample]\ncommand = "x"\n'
                            if toml else '{"other":true,"mcpServers":{"sample":{"command":"x"}}}'
                        )
                    install(client, root)
                    first = target.read_bytes()
                    install(client, root)
                    self.assertEqual(target.read_bytes(), first)
                    settings = (tomllib if toml else json).loads(first.decode())
                    servers = settings["mcp_servers" if toml else "mcpServers"]
                    if existing:
                        self.assertTrue(settings["other"])
                        self.assertEqual(servers["sample"], {"command": "x"})
                    directory = "${workspaceFolder}" if client == "cursor" else str(root)
                    self.assertEqual(servers[NAME], dict(command="uv", args=[
                        "--directory", directory, "run", "python", "server.py"
                    ]))

    def test_invalid_or_conflicting_settings_unchanged(self):
        for client, (_, relative) in CLIENTS.items():
            with self.subTest(client=client), temporary_project() as d:
                root = Path(d).resolve()
                target = root / relative
                target.parent.mkdir(exist_ok=True)
                install(client, root)
                for data in [b"invalid!", target.read_bytes().replace(b'"uv"', b'"custom"')]:
                    target.write_bytes(data)
                    with self.assertRaises(ValueError):
                        install(client, root)
                    self.assertEqual(data, target.read_bytes())
