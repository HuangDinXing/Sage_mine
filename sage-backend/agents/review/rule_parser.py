import functools
import re
from pathlib import Path

from schemas import Rule

DEFAULT_RULES_PATH = "/app/agents/review/default-rules.md"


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
        r"<(name|description)>.*?</\1>",
        "",
        content,
        flags=re.DOTALL,
    ).strip()

    return Rule(name=name, description=description, additional=additional)


def parse_rules_from_string(content: str) -> list[Rule]:
    """Parse rules from a string containing <rule> blocks.

    Raises ValueError when content is empty or no rules found, and propagates
    ValueError for individual rule validation.
    """
    if not content or not content.strip():
        msg = "Rules content is empty"
        raise ValueError(msg)

    matches = re.findall(r"<rule>(.*?)</rule>", content, re.DOTALL)

    if not matches:
        msg = "No rules found in provided content"
        raise ValueError(msg)

    return [_parse_rule(m) for m in matches]


@functools.lru_cache(maxsize=1)
def parse_rules(rules_file_path: str = DEFAULT_RULES_PATH) -> list[Rule]:
    """Parse rules from markdown file containing <rule> blocks."""
    path = Path(rules_file_path)

    if not path.exists():
        msg = f"Rules file not found: {rules_file_path}"
        raise FileNotFoundError(msg)

    content = path.read_text(encoding="utf-8")

    return parse_rules_from_string(content)


def rules_to_string(rules: list[Rule]) -> str:
    """Serialize a list of Rule objects back into the internal <rule>... XML-like format.

    This produces the same structure expected by parse_rules_from_string so that
    round-trip conversions preserve content.
    """
    parts: list[str] = []

    for r in rules:
        block_lines = ["<rule>"]
        block_lines.append(f"  <name>{r.name}</name>")
        block_lines.append(f"  <description>{r.description}</description>")
        if r.additional:
            # Keep additional content as-is (may include markdown or other tags)
            block_lines.append("")
            block_lines.append(r.additional.strip())
        block_lines.append("</rule>")
        parts.append("\n".join(block_lines))

    return "\n\n".join(parts)
