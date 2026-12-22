"""Generate an isolated synthetic home. Never copy actual settings into it."""
import json
import plistlib
import sys
from pathlib import Path


def populate(home):
    def put(name, data):
        path = home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(data if isinstance(data, bytes) else data.encode())

    token = "sk-" + "Z9" * 24
    mailbox = "canary" + "@" + ".".join(["example", "invalid"])
    address = ".".join(map(str, [10, 254, 253, 252]))
    secret = f"{token} {mailbox} {address} </script><script>canary()</script>"
    server = {"mcpServers": {"canary": {"command": secret, "env": {"TOKEN": token}}}}
    put(".claude/settings.json", json.dumps({"env": {"FAKE": secret}}))
    put(".claude.json", json.dumps({"projects": {"canary": server}}))
    put(".claude/agents/canary.md", secret)
    put(".codex/config.toml", f'[mcp_servers.canary]\ncommand = "{secret}"\n')
    put(".codex/agents/canary.toml", f'name = "{secret}"')
    put(".cursor/mcp.json", json.dumps(server))
    put(".cursor/rules/canary.mdc", secret)
    put(".mcp.json", json.dumps(server))
    put("crontab", f"# {secret}\nTOKEN={token}\n@daily codex {secret}\n0 4 * * * claude {secret}\n")
    put("Library/LaunchAgents/canary.plist", plistlib.dumps({
        "Label": mailbox, "ProgramArguments": ["cursor", secret]}, fmt=plistlib.FMT_BINARY))
    put(".config/systemd/user/canary.service", f"[Service]\nExecStart=codex {secret}\n")
    put(".config/systemd/user/canary.timer", "[Timer]\nOnBootSec=1h\n")
    return secret


if __name__ == "__main__":
    populate(Path(sys.argv[1]))
