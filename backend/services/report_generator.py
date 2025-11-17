"""Report generator service for converting thesis mistakes to formatted reports."""

from agents.mistakes_analysis.state import ThesisMistake

ANALYSIS_REPORT_TEMPLATE = """
### **錯誤類型:**
{rule_type}

### **錯誤位置:**
{location}

### **錯誤解釋:**
{explanation}

### **修改建議:**
{suggestion}

{original_content}

{modified_content}

---
"""


class ReportGenerator:
    """Service for generating formatted analysis reports from thesis mistakes."""

    def generate_report(self, results: list[ThesisMistake]) -> str:
        """Generate a formatted markdown report from thesis mistakes.

        Args:
            results: List of detected thesis mistakes

        Returns:
            Formatted markdown report string
        """
        if not results:
            return "在您的論文中沒有發現任何錯誤，沒有需要修改的地方。"

        report_parts = ["# 論文錯誤分析報告\n"]

        for i, result in enumerate(results, start=1):
            report_parts.append(f"## 錯誤 {i}\n")

            original_content = (
                f"""#### **修改前:**
```markdown
{result.original_content}
```"""
                if result.original_content
                else ""
            )

            modified_content = (
                f"""#### **修改後:**
```markdown
{result.modified_content}
```"""
                if result.modified_content
                else ""
            )

            report_parts.append(
                ANALYSIS_REPORT_TEMPLATE.format(
                    rule_type=result.rule_type,
                    location=result.location,
                    explanation=result.explanation,
                    suggestion=result.suggestion,
                    original_content=original_content,
                    modified_content=modified_content,
                ),
            )

        return "\n".join(report_parts)
