"""Local, read-only text accounting for Agent Skills. Ryan R."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
import yaml


def parse(path):
    lines = path.read_text(encoding="utf-8-sig").splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        raise ValueError("missing front matter")
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if end is None:
        raise ValueError("unclosed front matter")
    try:
        meta = yaml.safe_load("".join(lines[1:end]))
    except yaml.YAMLError:
        raise ValueError("invalid front matter") from None
    if not isinstance(meta, dict) or not all(
        isinstance(meta.get(k), str) and meta[k].strip() for k in ("name", "description")
    ):
        raise ValueError("missing name or description")
    return sum(len(meta[k]) for k in ("name", "description")), lines[end + 1:], end + 2


def prose(lines, first):
    """Ignore fenced examples. Match only identical complete paragraphs."""
    fence, block, start = None, [], first
    for number, line in enumerate(lines + ["\n"], first):
        text = line.strip()
        if fence:
            if re.fullmatch(re.escape(fence[0]) + "{%d,}" % len(fence), text):
                fence = None
            continue
        match = re.match(r"^(~{3,}|`{3,})", text)
        if match:
            fence = match.group()
        if not text or match or text.startswith("#"):
            if block:
                yield start, "".join(block).strip()
            block = []
        else:
            if not block:
                start = number
            block.append(line)


def audit(root, minimum=100):
    if minimum < 1 or root.is_symlink() or not root.is_dir():
        raise ValueError("expected a directory and a positive minimum")
    rows, errors, seen = [], [], defaultdict(list)
    def fail(error):
        raise error
    for parent, dirs, names in os.walk(root, onerror=fail, followlinks=False):
        dirs[:] = sorted(d for d in dirs if d != ".git" and not (Path(parent)/d).is_symlink())
        path = Path(parent) / "SKILL.md"
        if "SKILL.md" not in names or path.is_symlink() or not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        try:
            size, lines, first = parse(path)
        except (ValueError, OSError, RecursionError) as exc:
            message = str(exc) if type(exc) is ValueError else "cannot read or decode"
            errors.append(dict(file=rel, error=message))
            continue
        rows.append(dict(file=rel, discovery_chars=size, body_chars=sum(map(len,lines))))
        for n, paragraph in prose(lines, first):
            if len(paragraph) >= minimum:
                key = (sha256(paragraph.encode()).digest(), len(paragraph))
                seen[key].append(dict(file=rel, line=n))
    repeats = [dict(chars=length, locations=locations, extra_chars=length*(len(locations)-1))
               for (_, length), locations in seen.items() if len(locations)>1]
    repeats.sort(key=lambda x: -x["extra_chars"])
    return dict(discovery_chars=sum(s["discovery_chars"] for s in rows),
                skills=sorted(rows,key=lambda x: -x["body_chars"]), repeats=repeats, errors=errors)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("--min-chars", type=int, default=100)
    p.add_argument("--max-discovery", type=int)
    p.add_argument("--max-body", type=int)
    p.add_argument("--json", action="store_true")
    a = p.parse_args(argv)
    if any(v is not None and v < 0 for v in (a.max_discovery,a.max_body)):
        p.error("limits must be nonnegative")
    try:
        r = audit(a.root, a.min_chars)
    except (ValueError, OSError):
        p.error("cannot scan directory or invalid minimum")
    if not r["skills"] and not r["errors"]:
        p.error("no regular SKILL.md files found")
    r["over_budget"] = ((a.max_discovery is not None and r["discovery_chars"] > a.max_discovery)
                        or (a.max_body is not None and any(s["body_chars"] > a.max_body for s in r["skills"])))
    if a.json:
        print(json.dumps(r, indent=2))
    else:
        print(f"Discovery: {r['discovery_chars']} chars across {len(r['skills'])} skills")
        for s in r["skills"]:
            print(f"{s['body_chars']:>8} body | {s['discovery_chars']:>6} discovery | {s['file']!r}")
        for group in r["repeats"]:
            links = ", ".join(f"{v['file']!r}:{v['line']}" for v in group["locations"])
            print(f"Repeated {group['chars']} chars at {links}")
        for e in r["errors"]:
            print(f"{e['file']!r} | {e['error']}", file=sys.stderr)
        if r["over_budget"]:
            print("Budget exceeded", file=sys.stderr)
    return 2 if r["errors"] else int(r["over_budget"])


if __name__ == "__main__":
    sys.exit(main())
