import re
from pathlib import Path

from agents.mistakes_analysis.models import Rule

COMMON_MISTAKES_RULES_PATH = "/app/agents/mistakes_analysis/common-mistakes.md"


def _extract_tag(content: str, tag: str) -> str | None:
    """Extract content from XML-like tag."""
    if match := re.search(rf"<{tag}>(.*?)</{tag}>", content, re.DOTALL):
        return match.group(1).strip()
    return None


def _parse_rule(content: str) -> Rule:
    """Parse single rule block into Rule object."""
    name = _extract_tag(content, "name")
    description = _extract_tag(content, "description")

    if not name or not description:
        msg = "Rule missing required <name> or <description> tag"
        raise ValueError(msg)

    # Additional: remove name and description tags, keep remaining content
    additional = re.sub(
        r"<(name|description)>.*?</\1>", "", content, flags=re.DOTALL
    ).strip()

    return Rule(name=name, description=description, additional=additional)


def parse_rules(rules_file_path: str = COMMON_MISTAKES_RULES_PATH) -> list[Rule]:
    """Parse rules from markdown file containing <rule> blocks."""
    path = Path(rules_file_path)

    if not path.exists():
        msg = f"Rules file not found: {rules_file_path}"
        raise FileNotFoundError(msg)

    content = path.read_text(encoding="utf-8")

    if not content.strip():
        msg = f"Rules file is empty: {rules_file_path}"
        raise ValueError(msg)

    matches = re.findall(r"<rule>(.*?)</rule>", content, re.DOTALL)

    if not matches:
        msg = f"No rules found in file: {rules_file_path}"
        raise ValueError(msg)

    return [_parse_rule(m) for m in matches]
