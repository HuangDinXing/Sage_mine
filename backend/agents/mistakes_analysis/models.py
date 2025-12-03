from dataclasses import dataclass


@dataclass
class Rule:
    name: str
    description: str
    additional: str


@dataclass
class ThesisMistake:
    rule_type: str
    location: str
    explanation: str
    suggestion: str
