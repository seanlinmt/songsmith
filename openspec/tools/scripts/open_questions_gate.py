#!/usr/bin/env python3
"""Fail when a change's design.md still carries unresolved Open Questions.

The ``spec-driven`` schema tells authors to resolve build-affecting Open
Questions before writing tasks, but no validator enforces it. This gate makes
that instruction mechanical and portable: point it at any repository root that
holds ``openspec/changes/<id>/design.md``.

Strict mode (default) exits 1 when a question is unresolved, so an agent can
block implementation or archiving. ``--advisory`` reports the same findings and
exits 0, for proposal-time gates that must not fail on legitimately open work.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple

HEADING_RE = re.compile(r"^##\s+open questions\s*$", re.I)
NEXT_HEADING_RE = re.compile(r"^#{1,2}\s+")
BULLET_RE = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+(.*\S)")
PLACEHOLDER_RE = re.compile(
    r"^(none|none applicable|n/?a|no open questions)\b[.]?$", re.I
)
DEFERRED_RE = re.compile(r"^(deferred\b|.*\(deferred\))", re.I)


@dataclass
class Question:
    line: int
    text: str
    deferred: bool = False


def open_questions_section(text: str) -> List[Tuple[int, str]]:
    """Return ``(line_number, line)`` pairs inside ``## Open Questions``."""
    lines = text.splitlines()
    section: List[Tuple[int, str]] = []
    inside = False
    for number, line in enumerate(lines, start=1):
        if HEADING_RE.match(line.strip()):
            inside = True
            continue
        if inside and NEXT_HEADING_RE.match(line):
            break
        if inside:
            section.append((number, line))
    return section


def parse_questions(text: str) -> List[Question]:
    """Return unresolved questions, marking explicit deferrals."""
    questions: List[Question] = []
    for number, line in open_questions_section(text):
        match = BULLET_RE.match(line)
        if not match:
            continue
        body = match.group(1).strip()
        if PLACEHOLDER_RE.match(body):
            continue
        questions.append(
            Question(line=number, text=body, deferred=bool(DEFERRED_RE.match(body)))
        )
    return questions


def resolve_change_dir(root: Path, change: str) -> Optional[Path]:
    change_dir = root / "openspec" / "changes" / change
    return change_dir if change_dir.is_dir() else None


def active_changes(root: Path) -> List[str]:
    changes_dir = root / "openspec" / "changes"
    if not changes_dir.is_dir():
        return []
    return sorted(
        entry.name
        for entry in changes_dir.iterdir()
        if entry.is_dir() and entry.name != "archive"
    )


def check_change(root: Path, change: str, advisory: bool) -> dict:
    change_dir = resolve_change_dir(root, change)
    if change_dir is None:
        return {
            "change": change,
            "path": str(root / "openspec" / "changes" / change),
            "missing": True,
            "unresolved": [],
        }
    design_path = change_dir / "design.md"
    if not design_path.is_file():
        return {
            "change": change,
            "path": str(design_path),
            "missing": False,
            "unresolved": [],
        }
    questions = [q for q in parse_questions(design_path.read_text(encoding="utf-8")) if not q.deferred]
    return {
        "change": change,
        "path": str(design_path),
        "missing": False,
        "unresolved": [{"line": q.line, "text": q.text} for q in questions],
    }


def relative(root: Path, path: str) -> str:
    try:
        return str(Path(path).relative_to(root))
    except ValueError:
        return path


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Gate OpenSpec changes on unresolved design.md Open Questions."
    )
    parser.add_argument("--root", default=".", help="Repository root")
    parser.add_argument("--change", help="Change id to check")
    parser.add_argument("--all", action="store_true", help="Check every active change")
    parser.add_argument(
        "--advisory",
        action="store_true",
        help="Report findings but exit 0 (proposal-time gate)",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of text")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"error: root not found: {root}", file=sys.stderr)
        return 2

    if args.all:
        changes = active_changes(root)
    elif args.change:
        if resolve_change_dir(root, args.change) is None:
            print(
                f"error: change not found: openspec/changes/{args.change}",
                file=sys.stderr,
            )
            return 2
        changes = [args.change]
    else:
        parser.error("pass --change <id> or --all")

    results = [check_change(root, change, args.advisory) for change in changes]
    findings = [r for r in results if r["unresolved"]]

    if args.json:
        print(json.dumps({"root": str(root), "results": results}, indent=2))
    else:
        level = "WARN" if args.advisory else "ERROR"
        for result in findings:
            path = relative(root, result["path"])
            for question in result["unresolved"]:
                print(
                    f"OS014 {level} {path}:{question['line']} "
                    f"{result['change']}: unresolved open question: {question['text']}"
                )
        if findings:
            total = sum(len(r["unresolved"]) for r in findings)
            print(
                f"OS014 {level} {total} unresolved open question(s) in "
                f"{len(findings)} change(s)"
            )

    if args.advisory:
        return 0
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
