import re
from pathlib import Path

from agents.mistakes_analysis.state import Rule
from utils import logger

COMMON_MISTAKES_RULES_PATH = "/app/agents/mistakes_analysis/common-mistakes.md"


def parse_rules(rules_file_path: str = COMMON_MISTAKES_RULES_PATH) -> list[Rule]:
    """Parse rules from common-mistakes.md file.

    Extracts all <rule> blocks from the markdown file and parses them into
    structured Rule objects with name, description, and additional content.

    Args:
        rules_file_path (str): Path to the rules file. Defaults to COMMON_MISTAKES_RULES_PATH.

    Returns:
        list[Rule]: List of structured Rule objects with name, description,
            and additional content (examples, explanations, etc.).

    Raises:
        FileNotFoundError: If the rules file doesn't exist
        ValueError: If the rules file is empty or contains no rules

    Example:
        >>> rules = parse_rules()
        >>> print(len(rules))
        15
        >>> print(rules[0].name)
        '公式必須編號'
        >>> print(rules[0].description)
        '在論文中出現的每一個公式，都必須進行編號...'
    """
    rules_path = Path(rules_file_path)

    if not rules_path.exists():
        msg = f"Rules file not found: {rules_file_path}"
        raise FileNotFoundError(msg)

    content = rules_path.read_text(encoding="utf-8")

    if not content or not content.strip():
        msg = f"Rules file is empty: {rules_file_path}"
        raise ValueError(msg)

    # Extract all <rule>...</rule> blocks
    # Using DOTALL flag to match across newlines
    rule_pattern = r"<rule>(.*?)</rule>"
    matches = re.findall(rule_pattern, content, re.DOTALL)

    if not matches:
        msg = f"No rules found in file: {rules_file_path}"
        raise ValueError(msg)

    # Parse each rule into structured Rule object
    rules = []
    for match in matches:
        rule = _parse_single_rule(match)
        rules.append(rule)

    logger.debug(f"Parsed {len(rules)} rules from {rules_file_path}")

    return rules


def _parse_single_rule(rule_content: str) -> Rule:
    """Parse a single rule content into structured Rule object.

    Args:
        rule_content (str): Content inside <rule> tags (without the tags themselves)

    Returns:
        Rule: Structured Rule object with name, description, and additional content

    Raises:
        ValueError: If name or description tags are missing
    """
    # Extract name
    name_pattern = r"<name>(.*?)</name>"
    name_match = re.search(name_pattern, rule_content, re.DOTALL)
    if not name_match:
        msg = "Rule missing <name> tag"
        raise ValueError(msg)
    name = name_match.group(1).strip()

    # Extract description
    description_pattern = r"<description>(.*?)</description>"
    description_match = re.search(description_pattern, rule_content, re.DOTALL)
    if not description_match:
        msg = "Rule missing <description> tag"
        raise ValueError(msg)
    description = description_match.group(1).strip()

    # Extract additional content (everything except name and description)
    # Remove name tag
    content_without_name = re.sub(name_pattern, "", rule_content, flags=re.DOTALL)
    # Remove description tag
    additional = re.sub(
        description_pattern,
        "",
        content_without_name,
        flags=re.DOTALL,
    ).strip()

    return Rule(
        name=name,
        description=description,
        additional=additional,
    )
