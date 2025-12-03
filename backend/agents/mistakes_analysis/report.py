from agents.mistakes_analysis.models import ThesisMistake

ANALYSIS_REPORT_TEMPLATE = """
### **錯誤類型:**
{rule_type}

### **錯誤位置:**
{location}

### **錯誤解釋:**
{explanation}

### **修改建議:**
{suggestion}

---
"""


def generate_report(mistakes: list[ThesisMistake]) -> str:
    if not mistakes:
        return "在您的論文中沒有發現任何錯誤，沒有需要修改的地方。"

    report_parts = ["# 論文錯誤分析報告\n"]

    for i, mistake in enumerate(mistakes, start=1):
        report_parts.append(f"## 錯誤 {i}\n")

        report_parts.append(
            ANALYSIS_REPORT_TEMPLATE.format(
                rule_type=mistake.rule_type,
                location=mistake.location,
                explanation=mistake.explanation,
                suggestion=mistake.suggestion,
            ),
        )

    return "\n".join(report_parts)
