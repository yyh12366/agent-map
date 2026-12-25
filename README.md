# agent-map

**Trace a trigger through an agent to its output in one offline HTML file.**

Python 3.11+ · Standard library at runtime · MIT · [中文](#中文)

Explore all free browser-native tools & guides: https://yyh12366.github.io/

## Try it without scanning

From a source checkout in a POSIX shell, run the following command. Open
`dist/demo-map.html` in a browser with JavaScript enabled. All five workflows
and three devices are fictional.

```sh
PYTHONPATH=src python3 -m agent_map --demo
```

Click a node to highlight its lane and direct connections. Search for
`reviewer`, toggle **Cross-links**, or open **Devices** and pick a role.
**Esc** resets the map. On narrow screens, swipe horizontally across the lanes.

## Install and scan

Use a virtual environment. Installation needs a build backend, running the CLI
needs only Python. Output destinations must be new files.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
agent-map -o dist/local.html --json dist/local.json
```

Solid lines group related configuration. Dashed lines in a scan connect a
scheduler to a detected client when the first executable is `claude`, `codex`
or `cursor`. A wrapper or shell pipeline can hide that relationship. Counts
include declarations, including disabled or duplicate entries. A scan represents
one local device. It cannot establish actual traffic, job success or permissions.

| Source | Inspected locations |
| --- | --- |
| Claude Code | `.claude.json` including project MCP entries, `.claude/{settings,settings.local,mcp}.json`, `.claude/agents/*.md` |
| Codex | `.codex/config.toml` agent tables and MCP entries, `.codex/agents/*.toml` |
| Cursor | `.cursor/mcp.json`, `.cursor/agents/*.md`, `.cursor/rules/*.mdc` |
| Standalone MCP | `.mcp.json`, `mcp.json`, `.config/mcp/mcp.json` |
| User automation | `/usr/bin/crontab -l` when available, home-relative `Library/LaunchAgents/*.plist` and `.config/systemd/user/*.{service,timer}` |

Client and MCP paths are relative to home and the current directory. No recursive
project discovery. Role and rule files are counted by filename pattern. A service
and its timer count separately. Configuration parsers accept strict JSON, TOML
and plist. The CLI skips malformed documents and inputs over 4 MiB, excludes
symlink files and never runs commands found in settings. Missing sources may
simply be absent. An empty map does not prove there are no agents.

**Privacy.** The scanner constructs a new report from fixed labels, counts and
numeric connections. It omits raw names, hostnames, paths, commands, schedules,
environment variables and config values. The page has no remote assets, data
upload or analytics. Counts and tool choices can still identify a setup. Review
reports before sharing and use the demo for public examples.

## Reproduce and test

These commands use the checkout directly. Use fresh paths on each run.
`--root` replaces home and the working directory, and reads a `crontab` file
in that directory instead of querying the system.

```sh
export PYTHONPATH=src
python3 tests/fixture.py dist/mock-home
python3 -m agent_map --root dist/mock-home -o dist/mock-map.html --json dist/mock-map.json
python3 -m unittest discover -s tests -v
```

## Package and release

From a clean source tree with uv installed, run the tests above, then build
the source archive and wheel. Check the file lists, install the wheel in a
fresh environment and open its demo before tagging a release.

```sh
uv build --out-dir dist/packages
tar -tvzf dist/packages/agent_map-0.1.0.tar.gz
python3 -m zipfile -l dist/packages/agent_map-0.1.0-py3-none-any.whl
uv venv .wheel-check
uv pip install --python .wheel-check/bin/python --no-deps dist/packages/*.whl
.wheel-check/bin/agent-map --demo -o dist/wheel-demo.html
```

Keep inventories, local settings and generated files out of source control.
Verify that archive owners are generic and that no private metadata is present.
Check project name availability and version before publishing. After maintainer
approval, push the reviewed source and tag, attach only the two inspected
archives to the release, and use `uv publish dist/packages/*` only if that
directory contains exactly the approved archives. Drafts are in
[LAUNCH_POSTS.md](LAUNCH_POSTS.md).

## 中文

**一条命令，把入口、Agent 和出口画成可离线打开的交互图。**

需要 Python 3.11 或更高版本，运行时只用标准库。使用 MIT 许可证。

- **先看演示**　在源码目录执行 `PYTHONPATH=src python3 -m agent_map --demo`，用浏览器打开 `dist/demo-map.html`。五条泳道和三台设备均为虚构，不读取本机配置。
- **操作**　点击节点聚焦，输入角色、工具或设备名称搜索。用 Cross-links 切换跨组虚线，在 Devices 中选角色返回拓扑。按 Esc 重置。窄屏可横向滑动。
- **扫描**　按上方安装命令创建虚拟环境，运行 `agent-map -o dist/local.html --json dist/local.json`。输出只写新文件。默认检查主目录和当前目录下表中列出的配置，以及当前用户的 crontab、launchd 和 systemd。每次扫描只代表一台设备。
- **读图**　实线表示配置分组，虚线表示调度命令首个可执行文件与已发现的客户端匹配。包装脚本可能漏识别。角色和规则按文件计数，服务和计时器分开计数，重复或禁用配置也可能计入。图中无法判断实际调用、权限或执行结果。
- **隐私**　只保留固定标签、计数和数字连线。不会导出原始角色名、地址、路径、命令、环境变量或配置值。页面无需联网，不执行配置中的命令。工具组合和数量仍有辨识度，对外展示建议使用演示页。
- **离线验收**　按上方 Reproduce and test 执行。模拟目录由脚本生成，`--root` 只检查指定目录和其中的 crontab 文件。损坏、超限或不支持的配置可能漏计，空图也可能是未发现支持的文件。
- **打包发布**　按 Package and release 构建并检查源码包和安装包，在新环境验证命令行。发布前确认包名、版本和文件清单。仅在维护者批准后推送、上传或发布宣传稿。
