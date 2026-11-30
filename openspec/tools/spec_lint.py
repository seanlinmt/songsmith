"""Semantic lint for OpenSpec specs and changes.

OpenSpec validates delta syntax only. This tool enforces the contract in
openspec/project.md. It is read-only and uses only the Python standard library.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path


MIN_PURPOSE_LENGTH = 50

PURPOSE_HEADING = re.compile(r"^##\s+Purpose\s*$", re.IGNORECASE)
REQUIREMENTS_HEADING = re.compile(r"^##\s+Requirements\s*$", re.IGNORECASE)
ANY_HEADING = re.compile(r"^##\s+")
REQUIREMENT_HEADING = re.compile(r"^###\s+Requirement:\s*(.+?)\s*$")
SCENARIO_HEADING = re.compile(r"^####\s+(.+?)\s*$")
ID_LINE = re.compile(r"^\*\*ID\*\*:\s*(REQ-[a-z0-9-]+-\d{3})\s*$")
CLASS_LINE = re.compile(r"^\*\*Class\*\*:\s*([a-z]+)\s*$")
VERIFICATION_LINE = re.compile(r"^\*\*Verification\*\*:\s*(.+)$")
WHEN_LINE = re.compile(r"^\s*-\s*\*\*WHEN\*\*\s+", re.MULTILINE)
THEN_LINE = re.compile(r"^\s*-\s*\*\*THEN\*\*\s+", re.MULTILINE)

VALID_CLASSES = {
    "io",
    "ui",
    "state",
    "pure",
    "security",
    "performance",
    "privacy",
    "observability",
    "accessibility",
    "compatibility",
}
FAILURE_CLASSES = {"io", "ui", "state", "security"}

CONSTRAINTS_HEADING = re.compile(r"^##\s+Constraints\s*$", re.IGNORECASE)
NONE_APPLICABLE = re.compile(r"^\s*None applicable:", re.IGNORECASE)
CONSTRAINT_EXCEPTION = re.compile(r"^\s*-\s*C([1-6])\s+exception:", re.IGNORECASE)
CONSTRAINT_TOKEN = re.compile(r"\bC(\d+)\b")


@dataclass
class Issue:
    rule: str
    level: str
    path: str
    line: int | None
    message: str


@dataclass
class RawBlock:
    name: str
    raw: str
    line: int


@dataclass
class Scenario:
    title: str
    body: str
    line: int


@dataclass
class Requirement:
    name: str
    req_id: str | None
    cls: str | None
    verification: str | None
    text: str
    scenarios: list[Scenario] = field(default_factory=list)
    line: int = 0


@dataclass
class TaskItem:
    text: str
    checked: bool
    line: int
    req_ids: list[str] = field(default_factory=list)


@dataclass
class SpecDoc:
    capability: str
    path: Path
    purpose: str
    purpose_line: int | None
    requirement_blocks: list[RawBlock] = field(default_factory=list)


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def relative_path(root: Path, path: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def section_lines(lines: list[str], heading: re.Pattern[str]) -> tuple[int | None, list[str]]:
    for index, line in enumerate(lines):
        if heading.match(line):
            body: list[str] = []
            for body_line in lines[index + 1:]:
                if ANY_HEADING.match(body_line):
                    break
                body.append(body_line)
            return index, body
    return None, []


def parse_spec(path: Path, root: Path) -> SpecDoc:
    lines = read_text(path).splitlines()
    capability = path.parent.name
    purpose_index, purpose_lines = section_lines(lines, PURPOSE_HEADING)
    purpose = "\n".join(purpose_lines).strip()
    blocks: list[RawBlock] = []
    requirements_index, requirement_lines = section_lines(lines, REQUIREMENTS_HEADING)
    if requirements_index is not None:
        cursor = 0
        while cursor < len(requirement_lines):
            match = REQUIREMENT_HEADING.match(requirement_lines[cursor])
            if not match:
                cursor += 1
                continue
            start = cursor
            cursor += 1
            while cursor < len(requirement_lines) and not REQUIREMENT_HEADING.match(
                requirement_lines[cursor]
            ):
                cursor += 1
            blocks.append(
                RawBlock(
                    name=match.group(1).strip(),
                    raw="\n".join(requirement_lines[start:cursor]).rstrip(),
                    line=requirements_index + start + 2,
                )
            )
    return SpecDoc(
        capability=capability,
        path=path,
        purpose=purpose,
        purpose_line=(purpose_index + 1) if purpose_index is not None else None,
        requirement_blocks=blocks,
    )


def parse_requirement(block: RawBlock) -> Requirement:
    lines = block.raw.splitlines()
    req_id = None
    cls = None
    verification = None
    text_lines: list[str] = []
    scenarios: list[Scenario] = []
    cursor = 1
    while cursor < len(lines):
        line = lines[cursor]
        scenario_match = SCENARIO_HEADING.match(line)
        if scenario_match:
            start = cursor
            cursor += 1
            body_lines: list[str] = []
            while cursor < len(lines) and not SCENARIO_HEADING.match(lines[cursor]):
                body_lines.append(lines[cursor])
                cursor += 1
            scenarios.append(
                Scenario(
                    title=scenario_match.group(1).strip(),
                    body="\n".join(body_lines).strip(),
                    line=block.line + start,
                )
            )
            continue
        id_match = ID_LINE.match(line)
        if id_match:
            req_id = id_match.group(1)
        else:
            class_match = CLASS_LINE.match(line)
            if class_match:
                cls = class_match.group(1)
            else:
                verification_match = VERIFICATION_LINE.match(line)
                if verification_match:
                    verification = verification_match.group(1).strip()
                elif line.strip():
                    text_lines.append(line.strip())
        cursor += 1
    return Requirement(
        name=block.name,
        req_id=req_id,
        cls=cls,
        verification=verification,
        text="\n".join(text_lines),
        scenarios=scenarios,
        line=block.line,
    )


def iter_base_specs(root: Path) -> list[Path]:
    return sorted((root / "openspec" / "specs").glob("*/spec.md"))


def iter_active_changes(root: Path) -> list[Path]:
    changes = root / "openspec" / "changes"
    if not changes.is_dir():
        return []
    return sorted(
        path
        for path in changes.iterdir()
        if path.is_dir() and path.name != "archive"
    )


def purpose_issues(spec: SpecDoc, root: Path) -> list[Issue]:
    issues: list[Issue] = []
    rel = relative_path(root, spec.path)
    purpose = spec.purpose
    if not purpose:
        issues.append(Issue("OS001", "ERROR", rel, spec.purpose_line, "Purpose section is missing or empty"))
    elif purpose.startswith("TBD"):
        issues.append(Issue("OS001", "ERROR", rel, spec.purpose_line, "Purpose still starts with TBD"))
    elif len(purpose) < MIN_PURPOSE_LENGTH:
        issues.append(
            Issue(
                "OS001",
                "ERROR",
                rel,
                spec.purpose_line,
                f"Purpose is shorter than {MIN_PURPOSE_LENGTH} characters",
            )
        )
    return issues


def is_within(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def verification_issue(req: Requirement, rel: str, root: Path) -> Issue | None:
    if not req.verification:
        return Issue("OS011", "ERROR", rel, req.line, f"{req.name} has no verification")
    value = req.verification.strip().strip("`")
    path_text = value.split("::", 1)[0].strip() if "::" in value else value
    if "::" not in value and (" " in value or ("/" not in value and "." not in value)):
        return None
    path = Path(path_text)
    resolved = path if path.is_absolute() else root / path
    if resolved.exists():
        return None
    if path.is_absolute() and not is_within(resolved, root):
        return Issue("OS011", "WARNING", rel, req.line, f"External verification path not found: {path_text}")
    return Issue("OS011", "ERROR", rel, req.line, f"Verification path not found: {path_text}")


def parse_tasks(path: Path) -> list[TaskItem]:
    items: list[TaskItem] = []
    for line_no, line in enumerate(read_text(path).splitlines(), 1):
        match = re.match(r"^[-*]\s+\[([ xX])\]\s+(.+)$", line)
        if not match:
            continue
        text = match.group(2)
        items.append(
            TaskItem(
                text=text,
                checked=match.group(1).lower() == "x",
                line=line_no,
                req_ids=re.findall(r"REQ-[A-Za-z0-9-]+-\d{3}", text),
            )
        )
    return items


def requirement_issues(req: Requirement, spec: SpecDoc, root: Path) -> list[Issue]:
    issues: list[Issue] = []
    rel = relative_path(root, spec.path)

    if not req.req_id:
        issues.append(Issue("OS002", "ERROR", rel, req.line, f"{req.name} has no requirement ID"))
    else:
        prefix = f"REQ-{spec.capability}-"
        if not req.req_id.startswith(prefix) or not req.req_id[len(prefix):].isdigit():
            issues.append(
                Issue(
                    "OS002",
                    "ERROR",
                    rel,
                    req.line,
                    f"{req.req_id} does not match capability {spec.capability}",
                )
            )

    if not req.cls:
        issues.append(Issue("OS002", "ERROR", rel, req.line, f"{req.name} has no class"))
    elif req.cls not in VALID_CLASSES:
        issues.append(Issue("OS013", "ERROR", rel, req.line, f"{req.cls} is not a valid class"))

    if not req.scenarios:
        issues.append(Issue("OS003", "ERROR", rel, req.line, f"{req.name} has no scenario"))
    for scenario in req.scenarios:
        if not scenario.title.startswith("Scenario: "):
            issues.append(
                Issue("OS003", "ERROR", rel, scenario.line, f"Scenario title must start with 'Scenario: '")
            )
        if not WHEN_LINE.search(scenario.body) or not THEN_LINE.search(scenario.body):
            issues.append(
                Issue("OS003", "ERROR", rel, scenario.line, f"Scenario '{scenario.title}' needs WHEN and THEN lines")
            )

    def is_failure(scenario: Scenario) -> bool:
        return scenario.title.lower().endswith("- failure") or "(failure)" in scenario.title.lower()

    if req.scenarios and not any(not is_failure(scenario) for scenario in req.scenarios):
        issues.append(Issue("OS003", "ERROR", rel, req.line, f"{req.name} needs a happy-path scenario"))

    if req.cls in FAILURE_CLASSES:
        if not any(is_failure(scenario) for scenario in req.scenarios):
            issues.append(
                Issue("OS004", "ERROR", rel, req.line, f"{req.name} needs a '- failure' scenario")
            )

    verification = verification_issue(req, rel, root)
    if verification is not None:
        issues.append(verification)
    return issues


def duplicate_id_issues(specs: list[SpecDoc], root: Path) -> list[Issue]:
    counts: dict[str, list[tuple[SpecDoc, Requirement]]] = {}
    for spec in specs:
        for block in spec.requirement_blocks:
            req = parse_requirement(block)
            if req.req_id:
                counts.setdefault(req.req_id, []).append((spec, req))
    issues: list[Issue] = []
    for req_id, occurrences in counts.items():
        if len(occurrences) > 1:
            for spec, req in occurrences:
                issues.append(
                    Issue(
                        "OS002",
                        "ERROR",
                        relative_path(root, spec.path),
                        req.line,
                        f"Duplicate requirement ID {req_id}",
                    )
                )
    return issues


def constraints_issues(path: Path, root: Path) -> list[Issue]:
    lines = read_text(path).splitlines()
    index, body = section_lines(lines, CONSTRAINTS_HEADING)
    rel = relative_path(root, path)
    if index is None:
        return [Issue("OS010", "ERROR", rel, None, "Missing ## Constraints section")]
    issues: list[Issue] = []
    found = False
    for line in body:
        if NONE_APPLICABLE.match(line):
            found = True
            continue
        if CONSTRAINT_EXCEPTION.match(line):
            found = True
            continue
        for match in CONSTRAINT_TOKEN.finditer(line):
            number = int(match.group(1))
            if 1 <= number <= 6:
                found = True
            else:
                issues.append(
                    Issue("OS010", "ERROR", rel, index + 1, f"C{number} is not in the constraint register")
                )
    if not found:
        issues.append(Issue("OS010", "ERROR", rel, index + 1, "Constraints section cites no register ID"))
    return issues


def lint_spec(path: Path, root: Path) -> list[Issue]:
    spec = parse_spec(path, root)
    issues = purpose_issues(spec, root)
    issues.extend(constraints_issues(path, root))
    for block in spec.requirement_blocks:
        issues.extend(requirement_issues(parse_requirement(block), spec, root))
    return issues


DELTA_HEADINGS = {
    "ADDED": re.compile(r"^##\s+ADDED Requirements\s*$", re.IGNORECASE),
    "MODIFIED": re.compile(r"^##\s+MODIFIED Requirements\s*$", re.IGNORECASE),
    "REMOVED": re.compile(r"^##\s+REMOVED Requirements\s*$", re.IGNORECASE),
    "RENAMED": re.compile(r"^##\s+RENAMED Requirements\s*$", re.IGNORECASE),
}
IMPACT_HEADING = re.compile(r"^##\s+Impact\s*$", re.IGNORECASE)
FROM_LINE = re.compile(r"^\s*-?\s*FROM:\s*`?###\s*Requirement:\s*(.+?)`?\s*$")
TO_LINE = re.compile(r"^\s*-?\s*TO:\s*`?###\s*Requirement:\s*(.+?)`?\s*$")
REMOVED_BULLET = re.compile(r"^\s*-\s*`?###\s*Requirement:\s*(.+?)`?\s*$")
VALIDATE_REF = re.compile(r"openspec\s+(?:validate|archive)\s+(?!-)([a-z0-9-]+)")
BREAKING_ANY = re.compile(r"\*\*BREAKING\*\*", re.IGNORECASE)
BREAKING_NONE = re.compile(r"\*\*BREAKING\*\*\s*:?\s*none\b", re.IGNORECASE)


def has_breaking(text: str) -> bool:
    return bool(BREAKING_ANY.search(text)) and not bool(BREAKING_NONE.search(text))


@dataclass
class DeltaDoc:
    capability: str
    path: Path
    added: list[RawBlock] = field(default_factory=list)
    modified: list[RawBlock] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    renamed: list[tuple[str, str]] = field(default_factory=list)


@dataclass
class Proposal:
    affected_specs: list[str] = field(default_factory=list)
    affected_code: list[str] = field(default_factory=list)
    breaking: bool = False


def parse_blocks(lines: list[str], offset: int = 0) -> list[RawBlock]:
    blocks: list[RawBlock] = []
    cursor = 0
    while cursor < len(lines):
        match = REQUIREMENT_HEADING.match(lines[cursor])
        if not match:
            cursor += 1
            continue
        start = cursor
        cursor += 1
        while cursor < len(lines) and not REQUIREMENT_HEADING.match(lines[cursor]):
            cursor += 1
        blocks.append(
            RawBlock(
                name=match.group(1).strip(),
                raw="\n".join(lines[start:cursor]).rstrip(),
                line=offset + start + 1,
            )
        )
    return blocks


def parse_delta(path: Path) -> DeltaDoc:
    lines = read_text(path).splitlines()
    capability = path.parent.name
    sections: dict[str, list[str]] = {}
    offsets: dict[str, int] = {}
    for name, heading in DELTA_HEADINGS.items():
        index, body = section_lines(lines, heading)
        sections[name] = body
        offsets[name] = (index + 2) if index is not None else 0
    removed: list[str] = []
    for line in sections["REMOVED"]:
        match = REQUIREMENT_HEADING.match(line)
        if match:
            removed.append(match.group(1).strip())
            continue
        bullet = REMOVED_BULLET.match(line)
        if bullet:
            removed.append(bullet.group(1).strip())
    renamed: list[tuple[str, str]] = []
    current: dict[str, str] = {}
    for line in sections["RENAMED"]:
        from_match = FROM_LINE.match(line)
        to_match = TO_LINE.match(line)
        if from_match:
            current["from"] = from_match.group(1).strip()
        elif to_match:
            current["to"] = to_match.group(1).strip()
            if "from" in current:
                renamed.append((current["from"], current["to"]))
                current = {}
    return DeltaDoc(
        capability=capability,
        path=path,
        added=parse_blocks(sections["ADDED"], offsets["ADDED"]),
        modified=parse_blocks(sections["MODIFIED"], offsets["MODIFIED"]),
        removed=removed,
        renamed=renamed,
    )


def parse_proposal(path: Path) -> Proposal:
    text = read_text(path)
    affected_specs: list[str] = []
    affected_code: list[str] = []
    in_impact = False
    in_code = False
    for line in text.splitlines():
        if IMPACT_HEADING.match(line):
            in_impact = True
            continue
        if in_impact and ANY_HEADING.match(line):
            in_impact = False
        if not in_impact:
            continue
        specs_match = re.match(r"^\s*-\s*Affected specs:\s*(.+)$", line, re.IGNORECASE)
        if specs_match:
            raw = specs_match.group(1).strip()
            if raw.lower() == "none":
                affected_specs = ["none"]
            else:
                tokens = re.findall(r"`([^`]+)`", raw)
                affected_specs = tokens if tokens else [item.strip() for item in raw.split(",") if item.strip()]
            in_code = False
            continue
        code_match = re.match(r"^\s*-\s*Affected code:\s*(.*)$", line, re.IGNORECASE)
        if code_match:
            in_code = True
            value = code_match.group(1).strip()
            if value:
                affected_code.append(value)
            continue
        if in_code:
            item_match = re.match(r"^\s+-\s*(.+)$", line)
            if item_match:
                affected_code.append(item_match.group(1).strip())
            elif line.strip() and not line.startswith((" ", "\t")):
                in_code = False
    return Proposal(
        affected_specs=affected_specs,
        affected_code=affected_code,
        breaking=has_breaking(text),
    )


def extract_path(raw: str) -> str:
    match = re.search(r"`([^`]+)`", raw)
    if match:
        return match.group(1).strip()
    return raw.strip()


def check_code_path(raw: str, root: Path, rel: str, line: int | None) -> Issue | None:
    advisory = "(gitignored)" in raw or "(new)" in raw
    text = extract_path(raw)
    text = re.sub(r"\s*\((new|gitignored)\)\s*$", "", text).strip()
    original = Path(text)
    path = original if original.is_absolute() else root / original
    if path.exists():
        return None
    if advisory or text.endswith(".env"):
        return Issue("OS007", "WARNING", rel, line, f"Path not found (advisory): {text}")
    if original.is_absolute() and not is_within(path, root):
        return Issue("OS007", "WARNING", rel, line, f"External path not found (advisory): {text}")
    return Issue("OS007", "ERROR", rel, line, f"Path not found: {text}")


def delta_requirement_issues(delta: DeltaDoc, root: Path) -> list[Issue]:
    issues: list[Issue] = []
    pseudo = SpecDoc(
        capability=delta.capability,
        path=delta.path,
        purpose="",
        purpose_line=None,
    )
    for block in delta.added + delta.modified:
        issues.extend(requirement_issues(parse_requirement(block), pseudo, root))
    return issues


def lint_change(change_dir: Path, root: Path) -> list[Issue]:
    issues: list[Issue] = []
    change_name = change_dir.name
    rel_change = relative_path(root, change_dir)
    proposal_path = change_dir / "proposal.md"
    tasks_path = change_dir / "tasks.md"
    design_path = change_dir / "design.md"
    proposal = parse_proposal(proposal_path) if proposal_path.is_file() else None
    delta_docs = [parse_delta(path) for path in sorted((change_dir / "specs").glob("*/spec.md"))]

    if proposal is not None:
        expected = sorted(delta.capability for delta in delta_docs)
        if not delta_docs:
            if [item.lower() for item in proposal.affected_specs] != ["none"]:
                issues.append(
                    Issue("OS006", "ERROR", rel_change, None, "No delta specs; Affected specs must be none")
                )
        elif sorted(proposal.affected_specs) != expected:
            issues.append(
                Issue(
                    "OS006",
                    "ERROR",
                    rel_change,
                    None,
                    f"Affected specs {proposal.affected_specs} do not match delta directories {expected}",
                )
            )

    base_ids: set[str] = set()
    base_reqs_by_capability: dict[str, dict[str, Requirement]] = {}
    for delta in delta_docs:
        base_path = root / "openspec" / "specs" / delta.capability / "spec.md"
        base_reqs: dict[str, Requirement] = {}
        if base_path.is_file():
            base_spec = parse_spec(base_path, root)
            for block in base_spec.requirement_blocks:
                req = parse_requirement(block)
                base_reqs[req.name] = req
                if req.req_id:
                    base_ids.add(req.req_id)
        base_reqs_by_capability[delta.capability] = base_reqs

    used_ids = set(base_ids)
    for other in iter_active_changes(root):
        if other == change_dir:
            continue
        for path in sorted((other / "specs").glob("*/spec.md")):
            other_delta = parse_delta(path)
            for block in other_delta.added:
                req = parse_requirement(block)
                if req.req_id:
                    used_ids.add(req.req_id)

    for delta in delta_docs:
        base_reqs = base_reqs_by_capability[delta.capability]
        base_exists = (root / "openspec" / "specs" / delta.capability / "spec.md").is_file()
        local_ids: set[str] = set()
        for block in delta.added:
            req = parse_requirement(block)
            if req.name in base_reqs:
                issues.append(
                    Issue("OS005", "ERROR", relative_path(root, delta.path), block.line, f"ADDED {req.name} already exists")
                )
            if req.req_id and (req.req_id in used_ids or req.req_id in local_ids):
                issues.append(
                    Issue("OS005", "ERROR", relative_path(root, delta.path), block.line, f"ADDED ID {req.req_id} is already used")
                )
            if req.req_id:
                local_ids.add(req.req_id)
        # A MODIFIED block may name a requirement this delta renames, as documented in
        # openspec/AGENTS.md ("use RENAMED (name) plus MODIFIED (content) referencing the
        # new name"). Resolve that name back to its base requirement before checking the ID.
        renamed_sources = {to_name: from_name for from_name, to_name in delta.renamed}
        for block in delta.modified:
            req = parse_requirement(block)
            base_name = req.name if req.name in base_reqs else renamed_sources.get(req.name)
            if not base_exists or base_name is None:
                issues.append(
                    Issue("OS005", "ERROR", relative_path(root, delta.path), block.line, f"MODIFIED {req.name} does not exist")
                )
            else:
                base_req = base_reqs[base_name]
                if base_req.req_id and req.req_id and base_req.req_id != req.req_id:
                    issues.append(
                        Issue(
                            "OS005",
                            "ERROR",
                            relative_path(root, delta.path),
                            block.line,
                            f"MODIFIED ID {req.req_id} does not match base ID {base_req.req_id}",
                        )
                    )
        for name in delta.removed:
            if not base_exists or name not in base_reqs:
                issues.append(
                    Issue("OS005", "ERROR", relative_path(root, delta.path), None, f"REMOVED {name} does not exist")
                )
        for from_name, to_name in delta.renamed:
            if not base_exists or from_name not in base_reqs:
                issues.append(
                    Issue("OS005", "ERROR", relative_path(root, delta.path), None, f"RENAMED FROM {from_name} does not exist")
                )
            if base_exists and to_name in base_reqs:
                issues.append(
                    Issue("OS005", "ERROR", relative_path(root, delta.path), None, f"RENAMED TO {to_name} already exists")
                )
        issues.extend(delta_requirement_issues(delta, root))

    delta_ids: set[str] = set()
    for delta in delta_docs:
        for block in delta.added + delta.modified:
            req = parse_requirement(block)
            if req.req_id:
                delta_ids.add(req.req_id)
    tasks = parse_tasks(tasks_path) if tasks_path.is_file() else []
    task_ids = {req_id for item in tasks for req_id in item.req_ids}
    tasks_rel = relative_path(root, tasks_path)
    for req_id in sorted(delta_ids - task_ids):
        issues.append(Issue("OS008", "ERROR", tasks_rel, None, f"{req_id} has no task"))
    for req_id in sorted(task_ids - delta_ids):
        issues.append(Issue("OS008", "ERROR", tasks_rel, None, f"{req_id} is not in the delta spec"))

    if proposal is not None:
        for raw in proposal.affected_code:
            issue = check_code_path(raw, root, rel_change, None)
            if issue is not None:
                issues.append(issue)

    for path in (proposal_path, tasks_path):
        if not path.is_file():
            continue
        text = read_text(path)
        for match in VALIDATE_REF.finditer(text):
            referenced = match.group(1)
            if referenced != change_name:
                issues.append(
                    Issue(
                        "OS009",
                        "ERROR",
                        relative_path(root, path),
                        None,
                        f"References {referenced} instead of {change_name}",
                    )
                )

    if proposal is not None and (len(delta_docs) > 1 or proposal.breaking):
        required = [
            "## Context",
            "## Goals / Non-Goals",
            "## Decisions",
            "## Risks / Trade-offs",
            "## Migration Plan",
            "## Open Questions",
        ]
        if not design_path.is_file():
            issues.append(Issue("OS012", "ERROR", relative_path(root, design_path), None, "design.md is required"))
        else:
            design = read_text(design_path)
            for heading in required:
                if heading not in design:
                    issues.append(
                        Issue("OS012", "ERROR", relative_path(root, design_path), None, f"design.md is missing {heading}")
                    )

    return issues


def lint_tree(
    root: Path,
    change: str | None = None,
    spec: str | None = None,
    specs_only: bool = False,
) -> list[Issue]:
    root = root.resolve()
    if spec is not None:
        path = root / "openspec" / "specs" / spec / "spec.md"
        if not path.is_file():
            return [Issue("OS000", "ERROR", relative_path(root, path), None, "Spec not found")]
        docs = [parse_spec(p, root) for p in iter_base_specs(root)]
        issues = lint_spec(path, root)
        issues.extend(issue for issue in duplicate_id_issues(docs, root) if issue.path == relative_path(root, path))
        return issues
    if change is not None:
        change_dir = root / "openspec" / "changes" / change
        if not change_dir.is_dir():
            return [Issue("OS000", "ERROR", relative_path(root, change_dir), None, "Change not found")]
        return lint_change(change_dir, root)
    docs = [parse_spec(p, root) for p in iter_base_specs(root)]
    issues: list[Issue] = []
    for doc in docs:
        issues.extend(purpose_issues(doc, root))
        issues.extend(constraints_issues(doc.path, root))
        for block in doc.requirement_blocks:
            issues.extend(requirement_issues(parse_requirement(block), doc, root))
    issues.extend(duplicate_id_issues(docs, root))
    if not specs_only:
        for change_dir in iter_active_changes(root):
            issues.extend(lint_change(change_dir, root))
    return issues


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Semantic lint for OpenSpec specs")
    parser.add_argument("--root", default=".", help="Repository root")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--all", action="store_true", help="Lint base specs and active changes")
    group.add_argument("--specs", action="store_true", help="Lint base specs only")
    group.add_argument("--change", metavar="ID", help="Lint one active change")
    group.add_argument("--spec", metavar="ID", help="Lint one base spec")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.root)
    if not root.is_dir():
        print(f"error: root not found: {root}", file=sys.stderr)
        return 2
    issues = lint_tree(
        root,
        change=args.change,
        spec=args.spec,
        specs_only=args.specs,
    )
    for issue in issues:
        location = f"{issue.path}:{issue.line}" if issue.line is not None else issue.path
        print(f"{issue.rule} {issue.level} {location} {issue.message}")
    return 1 if any(issue.level == "ERROR" for issue in issues) else 0


if __name__ == "__main__":
    raise SystemExit(main())
