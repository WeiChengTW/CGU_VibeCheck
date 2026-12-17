#!/usr/bin/env python3
"""Validate checklist/catalog.json against checklist/schema.json and category docs."""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple


ID_PATTERN = re.compile(r"^(SEC|BUG)-[A-Z]+-\d{3}$")
PREFIX_PATTERN = re.compile(r"^(SEC|BUG)-[A-Z]+$")
SEMVER_PATTERN = re.compile(r"^\d+\.\d+\.\d+$")
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
CAT_FILE_PATTERN = re.compile(r"^categories/[0-9]{2}-[a-z0-9-]+\.md$")

DEFAULT_CATEGORIES = {
    "01-recon-and-config",
    "02-auth-and-session",
    "03-access-control-and-api",
    "04-input-output-and-client",
    "05-supply-chain-and-infra",
    "06-ai-llm-security",
    "07-functional-and-ux-bugs",
}
DEFAULT_APPLIES_TO = {"web", "api", "llm", "sandbox", "general"}
DEFAULT_MODES = {"passive", "browser_safe", "manual_authorized_only"}
DEFAULT_SEVERITIES = {"Critical", "High", "Medium", "Low", "Info"}

TOP_REQUIRED = {"version", "updated_at", "standards_referenced", "categories", "items"}
STD_REQUIRED = {"id", "name", "version", "scope"}
CAT_REQUIRED = {"id", "prefix", "name", "description", "file"}
ITEM_REQUIRED = {
    "id",
    "category",
    "title",
    "description",
    "standards",
    "applies_to",
    "mode",
    "severity_default",
    "check_steps",
    "remediation",
    "added_date",
    "source",
}
ITEM_ALLOWED = ITEM_REQUIRED | {"pass_criteria"}


def find_skill_root() -> Path:
    """Resolve the skill root (the checklist lives inside it) from this script's location."""
    return Path(__file__).resolve().parents[1]


def load_json_utf8(path: Path, label: str, errors: List[str]) -> Any:
    """Load a UTF-8 JSON file, recording clear errors on failure."""
    if not path.is_file():
        errors.append(f"{label} file not found: {path}")
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        errors.append(f"Failed to read {label} ({path}): {exc}")
        return None
    except UnicodeDecodeError as exc:
        errors.append(f"{label} is not valid UTF-8 ({path}): {exc}")
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        errors.append(f"{label} is not valid JSON ({path}): line {exc.lineno}, col {exc.colno}: {exc.msg}")
        return None


def is_valid_date(value: Any) -> bool:
    """Return True if value is a valid YYYY-MM-DD calendar date string."""
    if not isinstance(value, str) or not DATE_PATTERN.match(value):
        return False
    try:
        datetime.date.fromisoformat(value)
        return True
    except ValueError:
        return False


def check_non_empty_str(value: Any, min_len: int, field_path: str, errors: List[str]) -> bool:
    """Validate that value is a string meeting minimum length."""
    if not isinstance(value, str):
        errors.append(f"{field_path} must be a string, got {type(value).__name__}")
        return False
    if len(value.strip()) < min_len:
        errors.append(f"{field_path} must be at least {min_len} characters (got {len(value.strip())})")
        return False
    return True


def extract_schema_enums(schema: Any) -> Tuple[Set[str], Set[str], Set[str], Set[str]]:
    """Extract authoritative enum sets from schema.json when available."""
    if not isinstance(schema, dict):
        return DEFAULT_CATEGORIES, DEFAULT_APPLIES_TO, DEFAULT_MODES, DEFAULT_SEVERITIES
    props = schema.get("properties", {})
    item_props = props.get("items", {}).get("items", {}).get("properties", {})
    categories = set(item_props.get("category", {}).get("enum", DEFAULT_CATEGORIES))
    applies_to = set(item_props.get("applies_to", {}).get("items", {}).get("enum", DEFAULT_APPLIES_TO))
    modes = set(item_props.get("mode", {}).get("enum", DEFAULT_MODES))
    severities = set(item_props.get("severity_default", {}).get("enum", DEFAULT_SEVERITIES))
    return categories, applies_to, modes, severities


def validate_standards(standards_ref: Any, errors: List[str]) -> None:
    """Validate top-level standards_referenced array."""
    if not isinstance(standards_ref, list) or len(standards_ref) < 1:
        errors.append("standards_referenced must be a non-empty array")
        return
    for idx, entry in enumerate(standards_ref):
        ctx = f"standards_referenced[{idx}]"
        if not isinstance(entry, dict):
            errors.append(f"{ctx} must be an object")
            continue
        missing = sorted(STD_REQUIRED - set(entry.keys()))
        extra = sorted(set(entry.keys()) - STD_REQUIRED)
        if missing:
            errors.append(f"{ctx} missing required fields: {', '.join(missing)}")
        if extra:
            errors.append(f"{ctx} has unexpected fields: {', '.join(extra)}")
        check_non_empty_str(entry.get("id"), 2, f"{ctx}.id", errors)
        check_non_empty_str(entry.get("name"), 2, f"{ctx}.name", errors)
        check_non_empty_str(entry.get("version"), 1, f"{ctx}.version", errors)
        check_non_empty_str(entry.get("scope"), 2, f"{ctx}.scope", errors)


def validate_categories(
    categories: Any,
    valid_cat_ids: Set[str],
    categories_dir: Path,
    errors: List[str],
) -> Tuple[Dict[str, str], Dict[str, str]]:
    """Validate top-level categories array and return id->prefix and id->markdown text maps."""
    prefix_map: Dict[str, str] = {}
    md_texts: Dict[str, str] = {}
    if not isinstance(categories, list) or len(categories) < 7:
        errors.append("categories must be an array with at least 7 entries")
        return prefix_map, md_texts

    seen_ids: Set[str] = set()
    for idx, cat in enumerate(categories):
        ctx = f"categories[{idx}]"
        if not isinstance(cat, dict):
            errors.append(f"{ctx} must be an object")
            continue
        missing = sorted(CAT_REQUIRED - set(cat.keys()))
        extra = sorted(set(cat.keys()) - CAT_REQUIRED)
        if missing:
            errors.append(f"{ctx} missing required fields: {', '.join(missing)}")
        if extra:
            errors.append(f"{ctx} has unexpected fields: {', '.join(extra)}")

        cat_id = cat.get("id")
        if not isinstance(cat_id, str) or cat_id not in valid_cat_ids:
            errors.append(f"{ctx}.id invalid ({cat_id!r}); allowed: {sorted(valid_cat_ids)}")
            continue
        if cat_id in seen_ids:
            errors.append(f"Duplicate category id: {cat_id}")
            continue
        seen_ids.add(cat_id)

        prefix = cat.get("prefix")
        if not isinstance(prefix, str) or not PREFIX_PATTERN.match(prefix):
            errors.append(f"{ctx}.prefix invalid ({prefix!r}); expected ^(SEC|BUG)-[A-Z]+$")
        else:
            prefix_map[cat_id] = prefix

        check_non_empty_str(cat.get("name"), 2, f"{ctx}.name", errors)
        check_non_empty_str(cat.get("description"), 5, f"{ctx}.description", errors)

        cat_file = cat.get("file")
        expected_file = f"categories/{cat_id}.md"
        if not isinstance(cat_file, str) or not CAT_FILE_PATTERN.match(cat_file):
            errors.append(f"{ctx}.file invalid ({cat_file!r}); expected ^categories/[0-9]{{2}}-[a-z0-9-]+\\.md$")
        elif cat_file != expected_file:
            errors.append(f"{ctx}.file ({cat_file}) does not match expected {expected_file}")

        md_path = categories_dir / f"{cat_id}.md"
        if not md_path.is_file():
            errors.append(f"Missing category markdown file: {md_path}")
        else:
            try:
                content = md_path.read_text(encoding="utf-8")
                if not content.strip():
                    errors.append(f"Category markdown file is empty: {md_path}")
                else:
                    md_texts[cat_id] = content
            except (OSError, UnicodeDecodeError) as exc:
                errors.append(f"Failed to read category markdown as UTF-8 ({md_path}): {exc}")

    return prefix_map, md_texts


def validate_items(
    items: Any,
    valid_cat_ids: Set[str],
    valid_applies_to: Set[str],
    valid_modes: Set[str],
    valid_severities: Set[str],
    prefix_map: Dict[str, str],
    md_texts: Dict[str, str],
    categories_dir: Path,
    errors: List[str],
) -> Tuple[Counter, Counter, Counter]:
    """Validate all items and collect summary counters."""
    cat_counts: Counter = Counter()
    mode_counts: Counter = Counter()
    sev_counts: Counter = Counter()

    if not isinstance(items, list) or len(items) < 1:
        errors.append("items must be a non-empty array")
        return cat_counts, mode_counts, sev_counts

    seen_ids: Set[str] = set()
    for idx, item in enumerate(items):
        item_id = item.get("id") if isinstance(item, dict) else None
        ctx = f"items[{idx}]" + (f" ({item_id})" if isinstance(item_id, str) else "")

        if not isinstance(item, dict):
            errors.append(f"{ctx} must be an object")
            continue

        keys = set(item.keys())
        missing = sorted(ITEM_REQUIRED - keys)
        extra = sorted(keys - ITEM_ALLOWED)
        if missing:
            errors.append(f"{ctx} missing required fields: {', '.join(missing)}")
        if extra:
            errors.append(f"{ctx} has unexpected fields: {', '.join(extra)}")

        if not isinstance(item_id, str) or not ID_PATTERN.match(item_id):
            errors.append(f"{ctx}.id invalid ({item_id!r}); expected ^(SEC|BUG)-[A-Z]+-\\d{{3}}$")
        elif item_id in seen_ids:
            errors.append(f"Duplicate check ID detected: {item_id}")
        else:
            seen_ids.add(item_id)

        cat = item.get("category")
        if not isinstance(cat, str) or cat not in valid_cat_ids:
            errors.append(f"{ctx}.category invalid ({cat!r}); allowed: {sorted(valid_cat_ids)}")
        else:
            cat_counts[cat] += 1
            expected_prefix = prefix_map.get(cat)
            if expected_prefix and isinstance(item_id, str) and not item_id.startswith(f"{expected_prefix}-"):
                errors.append(f"{ctx}.id ({item_id}) does not match category prefix {expected_prefix}-")
            if cat not in md_texts:
                md_path = categories_dir / f"{cat}.md"
                if not md_path.is_file() or not md_path.read_text(encoding="utf-8").strip():
                    errors.append(f"Category file missing or empty for {ctx}: {md_path}")
            elif isinstance(item_id, str) and item_id not in md_texts[cat]:
                errors.append(f"{ctx}: ID {item_id} is not documented in {categories_dir / (cat + '.md')}")

        check_non_empty_str(item.get("title"), 3, f"{ctx}.title", errors)
        check_non_empty_str(item.get("description"), 10, f"{ctx}.description", errors)
        check_non_empty_str(item.get("remediation"), 10, f"{ctx}.remediation", errors)
        check_non_empty_str(item.get("source"), 3, f"{ctx}.source", errors)
        if "pass_criteria" in item:
            check_non_empty_str(item.get("pass_criteria"), 5, f"{ctx}.pass_criteria", errors)

        standards = item.get("standards")
        if not isinstance(standards, list) or len(standards) < 1:
            errors.append(f"{ctx}.standards must be a non-empty array")
        else:
            for s_idx, std in enumerate(standards):
                check_non_empty_str(std, 2, f"{ctx}.standards[{s_idx}]", errors)

        applies_to = item.get("applies_to")
        if not isinstance(applies_to, list) or len(applies_to) < 1:
            errors.append(f"{ctx}.applies_to must be a non-empty array")
        else:
            if len(set(applies_to)) != len(applies_to):
                errors.append(f"{ctx}.applies_to contains duplicate values: {applies_to}")
            for val in applies_to:
                if not isinstance(val, str) or val not in valid_applies_to:
                    errors.append(f"{ctx}.applies_to has invalid value ({val!r}); allowed: {sorted(valid_applies_to)}")

        mode = item.get("mode")
        if not isinstance(mode, str) or mode not in valid_modes:
            errors.append(f"{ctx}.mode invalid ({mode!r}); allowed: {sorted(valid_modes)}")
        else:
            mode_counts[mode] += 1

        sev = item.get("severity_default")
        if not isinstance(sev, str) or sev not in valid_severities:
            errors.append(f"{ctx}.severity_default invalid ({sev!r}); allowed: {sorted(valid_severities)}")
        else:
            sev_counts[sev] += 1

        steps = item.get("check_steps")
        if not isinstance(steps, list) or len(steps) < 1:
            errors.append(f"{ctx}.check_steps must be a non-empty array")
        else:
            for st_idx, step in enumerate(steps):
                check_non_empty_str(step, 5, f"{ctx}.check_steps[{st_idx}]", errors)

        added_date = item.get("added_date")
        if not is_valid_date(added_date):
            errors.append(f"{ctx}.added_date invalid ({added_date!r}); expected valid YYYY-MM-DD")

    return cat_counts, mode_counts, sev_counts


def main(argv: List[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Validate CGUAIR checklist/catalog.json against schema.json and category docs."
    )
    root = find_skill_root()
    parser.add_argument(
        "--catalog",
        type=Path,
        default=root / "checklist" / "catalog.json",
        help="Path to catalog.json (default: <skill_root>/checklist/catalog.json)",
    )
    parser.add_argument(
        "--schema",
        type=Path,
        default=None,
        help="Path to schema.json (default: <catalog_dir>/schema.json)",
    )
    parser.add_argument(
        "--categories-dir",
        type=Path,
        default=None,
        help="Path to categories markdown directory (default: <catalog_dir>/categories)",
    )
    args = parser.parse_args(argv)

    catalog_path = args.catalog.resolve()
    schema_path = args.schema.resolve() if args.schema else (catalog_path.parent / "schema.json")
    categories_dir = args.categories_dir.resolve() if args.categories_dir else (catalog_path.parent / "categories")

    errors: List[str] = []
    schema = load_json_utf8(schema_path, "schema.json", errors)
    catalog = load_json_utf8(catalog_path, "catalog.json", errors)

    if errors or not isinstance(catalog, dict):
        if catalog is not None and not isinstance(catalog, dict):
            errors.append("catalog.json root must be a JSON object")
        for err in errors:
            print(f"[ERROR] {err}", file=sys.stderr)
        return 1

    valid_cat_ids, valid_applies_to, valid_modes, valid_severities = extract_schema_enums(schema)

    top_keys = set(catalog.keys())
    missing_top = sorted(TOP_REQUIRED - top_keys)
    extra_top = sorted(top_keys - TOP_REQUIRED)
    if missing_top:
        errors.append(f"Top-level missing required fields: {', '.join(missing_top)}")
    if extra_top:
        errors.append(f"Top-level unexpected fields: {', '.join(extra_top)}")

    version = catalog.get("version")
    if not isinstance(version, str) or not SEMVER_PATTERN.match(version):
        errors.append(f"Top-level version invalid ({version!r}); expected X.Y.Z")

    updated_at = catalog.get("updated_at")
    if not is_valid_date(updated_at):
        errors.append(f"Top-level updated_at invalid ({updated_at!r}); expected valid YYYY-MM-DD")

    validate_standards(catalog.get("standards_referenced"), errors)
    prefix_map, md_texts = validate_categories(catalog.get("categories"), valid_cat_ids, categories_dir, errors)
    cat_counts, mode_counts, sev_counts = validate_items(
        catalog.get("items"),
        valid_cat_ids,
        valid_applies_to,
        valid_modes,
        valid_severities,
        prefix_map,
        md_texts,
        categories_dir,
        errors,
    )

    if errors:
        print(f"Validation FAILED with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    total = sum(cat_counts.values())
    print(f"Catalog validation PASSED: {catalog_path}")
    print(f"Version: {version} | Updated: {updated_at} | Total items: {total}")
    print("\nCounts by category:")
    for cat_id in sorted(cat_counts):
        print(f"  - {cat_id}: {cat_counts[cat_id]}")
    print("\nCounts by mode:")
    for mode in ("passive", "browser_safe", "manual_authorized_only"):
        print(f"  - {mode}: {mode_counts.get(mode, 0)}")
    print("\nCounts by default severity:")
    for sev in ("Critical", "High", "Medium", "Low", "Info"):
        print(f"  - {sev}: {sev_counts.get(sev, 0)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
