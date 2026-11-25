"""Spec check -- keep docs/spec/ in step with the module registry.

docs/spec/ is the language-neutral functional spec of the rack: what every
module does, not how the Python does it, written so the synth can be rebuilt
in another language (C# or C++). Each registered module type has one file,
``docs/spec/modules/<type>.md``, and its port and parameter tables must match
the code exactly -- names, signal kinds, defaults as JSON literals -- because
those names are what a saved patch is made of.

    python tools/spec_check.py check [TYPE ...]   # all types when none given
    python tools/spec_check.py skeleton TYPE      # a blank spec file for TYPE
    python tools/spec_check.py index              # rewrite the module index

``check`` exits 1 if any file is missing, has a gap left to fill, lacks a
section, or has a port/parameter row that no longer matches the code (a
renamed key, a changed default, a removed port). ``skeleton`` prints the file
a new module starts from, with every table row already filled from the class;
redirect it into ``docs/spec/modules/<type>.md`` and write the rest.
``index`` regenerates the per-category module index in docs/spec/README.md
from each file's one-line summary.

Needs nothing beyond the package itself (the model layer is stdlib-only).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

import pysynthrack.modules  # noqa: E402,F401  (registers every module type)
from pysynthrack.core.module import all_module_types, grouped_module_types  # noqa: E402

SPEC = REPO / "docs" / "spec"
MODULES_DIR = SPEC / "modules"
README = SPEC / "README.md"
INDEX_START = "<!-- module-index:start -->"
INDEX_END = "<!-- module-index:end -->"
FILL = "‹fill›"  # the gap marker skeletons carry

HEADINGS = [
    "## What it does",
    "## Inputs",
    "## Outputs",
    "## Parameters",
    "## Behaviour",
    "## Node UI",
    "## Persistence",
    "## Reconstruction notes",
]
# Implementation vocabulary that has no place in a what-not-how spec. Lines
# naming a source file or a reference implementation are exempt.
FORBIDDEN = [r"\bnumpy\b", r"\bndarray\b", r"\bnp\.", r"\(V,\s*F\)", r"\bdtype\b",
             r"\bscipy\b", r"\blfilter\b", r"\bsosfilt\b"]


def fmt_default(value) -> str:
    return "`" + json.dumps(value) + "`"


def section(text: str, heading: str) -> str:
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.strip() == heading), None)
    if start is None:
        return ""
    body = []
    for line in lines[start + 1:]:
        if line.startswith("## "):
            break
        body.append(line)
    return "\n".join(body)


def summary(text: str) -> str:
    for line in text.splitlines()[1:4]:
        if line.startswith("> "):
            return line[2:].strip()
    return ""


def check_one(type_name: str, cls) -> list[str]:
    path = MODULES_DIR / f"{type_name}.md"
    if not path.exists():
        return [f"missing {path.relative_to(REPO)}"]
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    errs: list[str] = []
    if not lines or not lines[0].startswith(f"# `{type_name}`"):
        errs.append(f"first line must start with '# `{type_name}`'")
    if not summary(text):
        errs.append("no '> one-line summary' under the title")
    if "‹fill" in text:
        errs.append(f"{text.count(chr(0x2039))} gap(s) still marked {FILL}")
    last = -1
    for heading in HEADINGS:
        idx = next((i for i, line in enumerate(lines) if line.strip() == heading), None)
        if idx is None:
            errs.append(f"missing section {heading!r}")
        elif idx < last:
            errs.append(f"section {heading!r} out of order")
        else:
            last = idx
    for heading, ports in (("## Inputs", cls.INPUT_PORTS), ("## Outputs", cls.OUTPUT_PORTS)):
        body = section(text, heading)
        names = {p.name for p in ports}
        for p in ports:
            row = rf"^\|\s*`{re.escape(p.name)}`\s*\|\s*{p.signal_kind}\s*\|"
            if not re.search(row, body, re.M):
                errs.append(f"{heading[3:]}: no row for port `{p.name}` ({p.signal_kind})")
        for name in re.findall(r"^\|\s*`([^`]+)`\s*\|", body, re.M):
            if name not in names:
                errs.append(f"{heading[3:]}: row for unknown port `{name}`")
    body = section(text, "## Parameters")
    for key, value in cls.DEFAULT_PARAMS.items():
        row = rf"^\|\s*`{re.escape(key)}`\s*\|[^|\n]+\|\s*{re.escape(fmt_default(value))}\s*\|"
        if not re.search(row, body, re.M):
            errs.append(f"Parameters: no row for `{key}` with default {fmt_default(value)}")
    for name in re.findall(r"^\|\s*`([^`]+)`\s*\|", body, re.M):
        if name not in cls.DEFAULT_PARAMS:
            errs.append(f"Parameters: row for unknown parameter `{name}`")
    for n, line in enumerate(lines, 1):
        if "src/" in line or "Reference" in line:
            continue
        for pat in FORBIDDEN:
            if re.search(pat, line, re.I):
                errs.append(f"line {n}: implementation vocabulary ({pat})")
    return errs


def cmd_check(types: list[str]) -> int:
    registry = all_module_types()
    unknown = [t for t in types if t not in registry]
    if unknown:
        print(f"unknown module type(s): {', '.join(unknown)}")
        return 2
    bad = 0
    for type_name in types or sorted(registry):
        errs = check_one(type_name, registry[type_name])
        if errs:
            bad += 1
            print(f"FAIL {type_name}: " + "; ".join(errs))
    if not types:
        extra = sorted(p.stem for p in MODULES_DIR.glob("*.md") if p.stem not in registry)
        for stem in extra:
            bad += 1
            print(f"FAIL {stem}: spec file for a type that is not registered")
    total = len(types or registry)
    print(f"{bad} problem file(s)" if bad else f"all {total} spec files match the registry")
    return 1 if bad else 0


def renderer_for(type_name: str) -> str:
    backend = (REPO / "src/pysynthrack/audio/numpy_backend.py").read_text(encoding="utf-8")
    m = re.search(rf'"{re.escape(type_name)}":\s*"(\w+)"', backend)
    if not m:
        return ("none of its own — drained by the engine's speaker pass "
                "(`src/pysynthrack/audio/numpy_backend.py`)")
    method = m.group(1)
    for path in [REPO / "src/pysynthrack/audio/numpy_backend.py",
                 *sorted((REPO / "src/pysynthrack/audio/renderers").glob("*.py"))]:
        if re.search(rf"^    def {method}\(", path.read_text(encoding="utf-8"), re.M):
            return f"`{method}` — `{path.relative_to(REPO).as_posix()}`"
    return f"`{method}`"


def type_guess(value) -> str:
    for kind, name in ((bool, "bool"), (int, "int"), (float, "float"), (str, "enum"),
                       (list, "list"), (dict, "map")):
        if isinstance(value, kind):
            return name
    return "?"


def cmd_skeleton(type_name: str) -> int:
    registry = all_module_types()
    if type_name not in registry:
        print(f"unknown module type {type_name!r}")
        return 2
    cls = registry[type_name]
    title = re.sub(r"(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])", " ", cls.__name__)
    module_file = Path(sys.modules[cls.__module__].__file__).resolve().relative_to(REPO)
    out = [
        f"# `{type_name}` — {title}",
        f"> {FILL}: one-line summary, at most ~20 words",
        "",
        "| Property | Value |",
        "|---|---|",
        f"| Category | {cls.CATEGORY} |",
        f"| Reference class | `{cls.__name__}` — `{module_file.as_posix()}` |",
        f"| Reference renderer | {renderer_for(type_name)} |",
        f"| Polyphony | {FILL} |",
        f"| Channels | {FILL} |",
        f"| Latency | {FILL} |",
        f"| External resources | {FILL} |",
        "", "## What it does", FILL, "", "## Inputs",
    ]
    if cls.INPUT_PORTS:
        out += ["| Port | Kind | Meaning, range & units | When unpatched |", "|---|---|---|---|"]
        out += [f"| `{p.name}` | {p.signal_kind} | {FILL} | {FILL} |" for p in cls.INPUT_PORTS]
    else:
        out.append("None.")
    out += ["", "## Outputs"]
    if cls.OUTPUT_PORTS:
        out += ["| Port | Kind | What it carries (range & units) |", "|---|---|---|"]
        out += [f"| `{p.name}` | {p.signal_kind} | {FILL} |" for p in cls.OUTPUT_PORTS]
    else:
        out.append("None.")
    out += ["", "## Parameters"]
    if cls.DEFAULT_PARAMS:
        out += ["| Key | Type | Default | Range / options | Unit | What it does |",
                "|---|---|---|---|---|---|"]
        out += [f"| `{k}` | {type_guess(v)} | {fmt_default(v)} | {FILL} | {FILL} | {FILL} |"
                for k, v in cls.DEFAULT_PARAMS.items()]
    else:
        out.append("None.")
    if cls.PARAM_ALIASES:
        pairs = ", ".join(f"`{a}` → `{c}`" for a, c in cls.PARAM_ALIASES.items())
        out += ["", f"Legacy keys accepted on load (written back under the new name): {pairs}."]
    out += ["", "## Behaviour", f"- {FILL}", "", "## Node UI", FILL, "",
            "## Persistence", FILL, "", "## Reconstruction notes", f"- {FILL}", ""]
    sys.stdout.write("\n".join(out))
    return 0


def cmd_index() -> int:
    text = README.read_text(encoding="utf-8")
    if INDEX_START not in text or INDEX_END not in text:
        print(f"{README.relative_to(REPO)} has no {INDEX_START} ... {INDEX_END} markers")
        return 2
    parts = []
    for category, types in grouped_module_types():
        parts += [f"### {category} ({len(types)})", "", "| Module | What it's for |", "|---|---|"]
        for type_name in types:
            path = MODULES_DIR / f"{type_name}.md"
            line = summary(path.read_text(encoding="utf-8")) if path.exists() else "*(no spec file)*"
            parts.append(f"| [`{type_name}`](modules/{type_name}.md) | {line} |")
        parts.append("")
    head, rest = text.split(INDEX_START, 1)
    tail = rest.split(INDEX_END, 1)[1]
    README.write_text(head + INDEX_START + "\n\n" + "\n".join(parts) + INDEX_END + tail,
                      encoding="utf-8")
    print(f"index rewritten: {sum(len(t) for _, t in grouped_module_types())} modules")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    p_check = sub.add_parser("check", help="check spec files against the registry")
    p_check.add_argument("types", nargs="*")
    p_skel = sub.add_parser("skeleton", help="print a blank spec file for a module type")
    p_skel.add_argument("type")
    sub.add_parser("index", help="rewrite the module index in docs/spec/README.md")
    args = parser.parse_args(argv)
    if args.cmd == "check":
        return cmd_check(args.types)
    if args.cmd == "skeleton":
        return cmd_skeleton(args.type)
    return cmd_index()


if __name__ == "__main__":
    sys.exit(main())
