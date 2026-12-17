#!/usr/bin/env python3
"""Initialize a campus security & bug audit report draft from checklist/catalog.json."""

from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Set


VALID_APPLIES_TO = {"web", "api", "llm", "sandbox", "general"}
VALID_BUG_ALIASES = {"bug", "bugs", "ux"}
VALID_CATEGORY_IDS = {
    "01-recon-and-config",
    "02-auth-and-session",
    "03-access-control-and-api",
    "04-input-output-and-client",
    "05-supply-chain-and-infra",
    "06-ai-llm-security",
    "07-functional-and-ux-bugs",
}


def find_project_root() -> Path:
    """Resolve the workspace/project root from this script's location."""
    return Path(__file__).resolve().parents[4]


def find_skill_root() -> Path:
    """Resolve the cgu-vibecheck skill root directory."""
    return Path(__file__).resolve().parents[1]


def parse_modules(raw_modules: str | None) -> List[str]:
    """Parse and validate comma-separated module names."""
    if not raw_modules or not raw_modules.strip() or raw_modules.strip().lower() == "all":
        return []
    tokens = [tok.strip().lower() for tok in raw_modules.split(",") if tok.strip()]
    allowed = VALID_APPLIES_TO | VALID_BUG_ALIASES | VALID_CATEGORY_IDS
    unknown = [tok for tok in tokens if tok not in allowed]
    if unknown:
        raise ValueError(
            f"Unknown module(s): {', '.join(unknown)}. "
            f"Supported: {', '.join(sorted(VALID_APPLIES_TO | {'bug', 'all'}))} or category IDs."
        )
    return tokens


def filter_items(items: List[Dict[str, Any]], modules: List[str]) -> List[Dict[str, Any]]:
    """Filter catalog items by requested modules (empty list returns all)."""
    if not modules:
        return list(items)

    want_bug = any(m in VALID_BUG_ALIASES for m in modules)
    want_applies = {m for m in modules if m in VALID_APPLIES_TO}
    want_cats = {m for m in modules if m in VALID_CATEGORY_IDS}

    selected: List[Dict[str, Any]] = []
    for item in items:
        item_id = str(item.get("id", ""))
        category = str(item.get("category", ""))
        applies_to = set(item.get("applies_to", []))

        match_bug = want_bug and (item_id.startswith("BUG-") or category == "07-functional-and-ux-bugs")
        match_applies = bool(applies_to & want_applies)
        match_cat = category in want_cats

        if match_bug or match_applies or match_cat:
            selected.append(item)
    return selected


def build_checklist_table(items: List[Dict[str, Any]]) -> str:
    """Render selected items as a Markdown tracking table."""
    if not items:
        return "_（依指定模組未篩選出任何檢查項目）_"
    lines = [
        "| Check ID | 分類 | 標題 | 檢查模式 (`mode`) | 預設嚴重度 | 適用對象 | 狀態 | 備註 |",
        "| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :--- |",
    ]
    for item in items:
        item_id = item.get("id", "")
        category = item.get("category", "")
        title = str(item.get("title", "")).replace("|", "\\|")
        mode = item.get("mode", "")
        sev = item.get("severity_default", "")
        applies = ", ".join(item.get("applies_to", []))
        status = "PENDING_AUTH" if mode == "manual_authorized_only" else "TODO"
        lines.append(
            f"| `{item_id}` | `{category}` | {title} | `{mode}` | `{sev}` | {applies} | `{status}` | |"
        )
    return "\n".join(lines)


def build_manual_reverify_section(items: List[Dict[str, Any]]) -> str:
    """Render items requiring authorized white-box or isolated staging verification."""
    manual_items = [item for item in items if item.get("mode") == "manual_authorized_only"]
    if not manual_items:
        return "- 本次載入模組無需標記 `manual_authorized_only` 之項目。"
    lines = [
        "| Check ID | 標題 | 預設嚴重度 | 建議白箱／授權複驗方法 |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for item in manual_items:
        item_id = item.get("id", "")
        title = str(item.get("title", "")).replace("|", "\\|")
        sev = item.get("severity_default", "")
        steps = item.get("check_steps", [])
        hint = str(steps[0]).replace("|", "\\|") if steps else "依白箱程式碼與獨立測試環境授權複驗。"
        lines.append(f"| `{item_id}` | {title} | `{sev}` | {hint} |")
    return "\n".join(lines)


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate an initial Markdown audit report from checklist/catalog.json."
    )
    project_root = find_project_root()
    skill_root = find_skill_root()

    parser.add_argument("--project", required=True, help="Target project or system name")
    parser.add_argument(
        "--modules",
        default="all",
        help="Comma-separated modules: web,api,llm,sandbox,general,bug (default: all)",
    )
    parser.add_argument("--output", required=True, type=Path, help="Output Markdown report path")
    parser.add_argument(
        "--catalog",
        type=Path,
        default=project_root / "checklist" / "catalog.json",
        help="Path to catalog.json (default: <project_root>/checklist/catalog.json)",
    )
    parser.add_argument(
        "--template",
        type=Path,
        default=skill_root / "assets" / "audit-report-template.md",
        help="Path to Markdown template (default: skill assets/audit-report-template.md)",
    )
    parser.add_argument(
        "--date",
        default=datetime.date.today().isoformat(),
        help="Audit date in YYYY-MM-DD format (default: today)",
    )
    args = parser.parse_args(argv)

    try:
        modules = parse_modules(args.modules)
    except ValueError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1

    catalog_path = args.catalog.resolve()
    template_path = args.template.resolve()
    output_path = args.output.resolve()

    if not catalog_path.is_file():
        print(f"[ERROR] catalog.json not found: {catalog_path}", file=sys.stderr)
        return 1
    if not template_path.is_file():
        print(f"[ERROR] Report template not found: {template_path}", file=sys.stderr)
        return 1

    try:
        catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
        template = template_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        print(f"[ERROR] Failed to load catalog or template: {exc}", file=sys.stderr)
        return 1

    items = catalog.get("items", [])
    selected = filter_items(items, modules)
    modules_label = ", ".join(modules) if modules else "all (web, api, llm, sandbox, general, bug)"

    rendered = template
    replacements = {
        "{{PROJECT_NAME}}": args.project.strip(),
        "{{AUDIT_DATE}}": args.date.strip(),
        "{{MODULES}}": modules_label,
        "{{TOTAL_CHECKS}}": str(len(selected)),
        "{{CATALOG_VERSION}}": str(catalog.get("version", "unknown")),
        "{{CHECKLIST_TABLE}}": build_checklist_table(selected),
        "{{MANUAL_REVERIFY_SECTION}}": build_manual_reverify_section(selected),
    }
    for key, val in replacements.items():
        rendered = rendered.replace(key, val)

    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        # reports hold vuln details: self-ignore the folder so a forgotten root .gitignore can't publish it
        ignore = output_path.parent / ".gitignore"
        if not ignore.exists():
            ignore.write_text("*\n", encoding="utf-8")
        output_path.write_text(rendered, encoding="utf-8")
    except OSError as exc:
        print(f"[ERROR] Failed to write output report ({output_path}): {exc}", file=sys.stderr)
        return 1

    print(f"Audit report initialized: {output_path}")
    print(f"Project: {args.project} | Modules: {modules_label} | Checks loaded: {len(selected)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
