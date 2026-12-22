import argparse
import json
from pathlib import Path

from .scan import demo, scan


def main():
    parser = argparse.ArgumentParser(description="Create an offline agent map (new files only).")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--demo", action="store_true", help="Use fictional data only")
    mode.add_argument("--root", type=Path, help="Isolated home folder, including a crontab export")
    parser.add_argument("-o", "--output", type=Path, help="HTML destination")
    parser.add_argument("--json", type=Path, help="Also write the anonymous inventory as JSON")
    args = parser.parse_args()
    output = args.output or Path("dist/demo-map.html" if args.demo else "agent-map.html")
    try:
        report = demo() if args.demo else scan(args.root)
        data = json.dumps(report, ensure_ascii=False, indent=2).replace("<", r"\u003c")
        page = Path(__file__).with_name("map.html").read_text(encoding="utf-8")
        files = [(output, page.replace("__REPORT__", data))]
        if args.json:
            files.append((args.json, data + "\n"))
        if len({p.resolve() for p, _ in files}) != len(files) or any(p.exists() for p, _ in files):
            parser.error("Choose distinct, unused output files.")
        for path, content in files:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("x", encoding="utf-8") as stream:
                stream.write(content)
    except (OSError, ValueError, RuntimeError):
        parser.error("Cannot read the scan root or write the report. Check paths and permissions.")
    print(f"Saved {len(files)} file(s). Lanes: {len(report['lanes'])}. Skipped: {report['skipped']}.")


if __name__ == "__main__":
    main()
