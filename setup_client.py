"""Install a Lazada MCP template in this project's client settings."""
import argparse
import json
from pathlib import Path
import stat
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parent
CLIENTS = {
    "cursor": ("cursor", ".cursor/mcp.json"),
    "claude": ("claude-code", ".mcp.json"),
    "codex": ("codex", ".codex/config.toml"),
    "gemini": ("gemini", ".gemini/settings.json"),
    "antigravity": ("antigravity", ".agents/mcp_config.json"),
}
NAME = "lazada-mcp"


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON keys. Resolve them before setup.")
    return obj


def install(client, root=ROOT):
    folder, relative = CLIENTS[client]
    target = root / relative
    if target.is_symlink() or target.parent.resolve() != target.parent:
        raise ValueError(f"Refusing to replace linked settings at {target}")
    template = (ROOT / "clients" / folder / target.name).read_text(encoding="utf-8")
    exists = target.exists()
    original = target.read_bytes() if exists else b""
    text = original.decode("utf-8-sig")
    toml = target.suffix == ".toml"
    if toml:
        key = "mcp_servers"
        settings = tomllib.loads(text)
        entry = tomllib.loads(template)[key][NAME]
    else:
        key = "mcpServers"
        settings = json.loads(text, object_pairs_hook=unique_keys) if exists else {}
        entry = json.loads(template)[key][NAME]
    if not isinstance(settings, dict) or not isinstance(settings.get(key, {}), dict):
        raise ValueError(f"Expected a settings object containing a {key} table")
    servers = settings.setdefault(key, {})
    if "--directory" not in entry["args"]:
        entry["args"][:0] = ["--directory", str(root)]
    if NAME in servers:
        if servers[NAME] != entry:
            raise ValueError(f"{target} already has different {NAME} settings. Review them before retrying.")
        return f"Already configured in {target}"

    servers[NAME] = entry
    if toml:
        fields = "".join(f"{k} = {json.dumps(v, ensure_ascii=False)}\n" for k, v in entry.items())
        updated = text + f"\n[mcp_servers.{NAME}]\n" + fields
        tomllib.loads(updated)
    else:
        updated = json.dumps(settings, indent=2, ensure_ascii=False, allow_nan=False) + "\n"

    target.parent.mkdir(exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as temp:
        staging = Path(temp.name)
    try:
        staging.write_bytes(updated.encode("utf-8"))
        if exists:
            staging.chmod(stat.S_IMODE(target.stat().st_mode))
        if target.exists() != exists or (exists and target.read_bytes() != original):
            raise ValueError("Settings changed during setup. Please retry.")
        staging.replace(target)
    finally:
        staging.unlink(missing_ok=True)
    return f"Configured {target}. Restart your client and approve {NAME} if prompted."


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("client", choices=CLIENTS)
    try:
        print(install(parser.parse_args().client))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Setup failed: {error}\n")
