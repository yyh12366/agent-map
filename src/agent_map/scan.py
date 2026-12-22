"""Reduce configuration to counts and fixed labels before constructing a report."""
import json
import plistlib
import re
import shlex
import subprocess
import tomllib
from collections import Counter
from pathlib import Path
from xml.parsers.expat import ExpatError

CLIENTS = {"claude": "Claude Code", "codex": "Codex", "cursor": "Cursor"}
LIMIT = 4 * 1024 * 1024


def lane(source, agent, output, device, notes):
    return {"nodes": [source, agent, output], "device": device, "notes": notes}


def demo():
    return {
        "mode": "Demo", "skipped": 0,
        "lanes": [
            lane("Pull request", "Code reviewer", "Review notes", "Workstation",
                 ["Repository event", "Claude Code", "Code host"]),
            lane("Issue assigned", "Patch builder", "Draft patch", "Build runner",
                 ["Task queue", "Codex", "Version control"]),
            lane("Editor command", "Test writer", "Test suite", "Workstation",
                 ["Manual trigger", "Cursor", "Workspace"]),
            lane("Nightly timer", "Release editor", "Changelog", "Build runner",
                 ["Scheduled job", "Codex", "Docs workspace"]),
            lane("Service alert", "Incident triage", "Team digest", "Ops node",
                 ["Monitoring event", "Claude Code", "Notification channel"]),
        ],
        "links": [[0, 4], [4, 8], [9, 13], [10, 14]],
    }


def mapping(value):
    return value if isinstance(value, dict) else {}


def scan(root=None):
    live = root is None
    home = Path.home() if live else Path(root)
    if not home.is_dir():
        raise ValueError("Invalid scan root")
    bases = list(dict.fromkeys([home, Path.cwd()] if live else [home]))
    skipped = 0
    lanes, links = [], []
    clients = {}
    jobs = Counter()
    targets = set()

    def read(base, relative, parse):
        nonlocal skipped
        path = base / relative
        try:
            if not path.is_file():
                return None
            if not path.resolve().is_relative_to(base.resolve()) or path.is_symlink():
                skipped += 1
                return None
            with path.open("rb") as stream:
                data = stream.read(LIMIT + 1)
            if len(data) > LIMIT:
                raise ValueError
            return parse(data)
        except (OSError, ValueError, OverflowError, RecursionError, ExpatError,
                plistlib.InvalidFileException):
            skipped += 1
            return None

    def config(data):
        obj = json.loads(data)
        if not isinstance(obj, dict):
            raise ValueError
        return obj

    def servers(obj):
        return sum(isinstance(v, dict) for v in mapping(obj).values())

    def job(kind, command):
        jobs[kind] += 1
        try:
            args = shlex.split(command) if isinstance(command, str) else command
            if isinstance(args, list) and args and isinstance(args[0], str):
                executable = Path(args[0]).name
                if executable in CLIENTS:
                    targets.add(executable)
        except ValueError:
            pass

    def cron(data):
        for line in data.splitlines():
            line = line.strip()
            if not line or line.startswith("#") or re.match(r"\w+\s*=", line):
                continue
            fields = line.split(None, 1 if line.startswith("@") else 5)
            if len(fields) == (2 if line.startswith("@") else 6):
                job("cron", fields[-1])

    for name, label in CLIENTS.items():
        files = roles = tools = 0
        for base in bases:
            folder = base / f".{name}"
            for pattern in {"claude": ["agents/*.md"], "codex": ["agents/*.toml"],
                            "cursor": ["agents/*.md", "rules/*.mdc"]}[name]:
                roles += sum(p.is_file() and not p.is_symlink()
                             and p.resolve().is_relative_to(base.resolve())
                             for p in folder.glob(pattern))
            if name == "codex":
                cfg = read(base, ".codex/config.toml", lambda b: tomllib.loads(b.decode()))
                if cfg is not None:
                    files += 1
                    roles += servers(cfg.get("agents"))
                    tools += servers(cfg.get("mcp_servers"))
            else:
                paths = [".cursor/mcp.json"] if name == "cursor" else [
                    ".claude.json", ".claude/settings.json", ".claude/settings.local.json",
                    ".claude/mcp.json"]
                for path in paths:
                    cfg = read(base, path, config)
                    if cfg is not None:
                        files += 1
                        tools += servers(cfg.get("mcpServers"))
                        for project in mapping(cfg.get("projects")).values():
                            tools += servers(mapping(project).get("mcpServers"))
        if files or roles:
            clients[name] = len(lanes)
            lanes.append(lane("Editor" if name == "cursor" else "Command line", label,
                              f"MCP entries · {tools}", "Local device",
                              [f"Config files · {files}", f"Role or rule entries · {roles}",
                               "Client configuration"]))

    shared = 0
    for base in bases:
        for path in (".mcp.json", "mcp.json", ".config/mcp/mcp.json"):
            cfg = read(base, path, config)
            if cfg:
                shared += servers(cfg.get("mcpServers", cfg.get("servers")))
    if shared:
        lanes.append(lane("MCP config", "Shared tools", f"MCP entries · {shared}",
                          "Local device", ["Standalone settings", "Tool registry", "Client unknown"]))

    if live:
        try:
            result = subprocess.run(["/usr/bin/crontab", "-l"], capture_output=True, timeout=5)
            if result.returncode == 0:
                cron(result.stdout.decode(errors="replace"))
            elif b"no crontab" not in result.stderr:
                skipped += 1
        except FileNotFoundError:
            pass
        except (OSError, subprocess.TimeoutExpired):
            skipped += 1
    else:
        data = read(home, "crontab", bytes.decode)
        if data:
            cron(data)
    for path in (home / "Library/LaunchAgents").glob("*.plist"):
        cfg = read(home, path.relative_to(home), plistlib.loads)
        if isinstance(cfg, dict) and ("Program" in cfg or "ProgramArguments" in cfg):
            job("launchd", [cfg["Program"]] if "Program" in cfg else cfg["ProgramArguments"])
    for path in (home / ".config/systemd/user").glob("*"):
        if path.suffix not in (".service", ".timer"):
            continue
        data = read(home, path.relative_to(home), bytes.decode)
        if data:
            match = re.search(r"(?m)^\s*ExecStart\s*=\s*(.+)$", data)
            job("systemd", match[1] if match else "")
    if jobs:
        start = len(lanes) * 3
        links.extend([start, clients[key] * 3 + 1] for key in clients if key in targets)
        lanes.append(lane("Schedulers", "Automation", f"Entries · {sum(jobs.values())}",
                          "Local device", [" · ".join(f"{k} {v}" for k, v in jobs.items()),
                                           "User jobs & units", "Execution unknown"]))
    return {"mode": "Inventory", "lanes": lanes, "links": links, "skipped": skipped}
