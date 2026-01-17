from dataclasses import dataclass


@dataclass
class ThesisMistake:
    rule_type: str
    location: str
    explanation: str
    suggestion: str
