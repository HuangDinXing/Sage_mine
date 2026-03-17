from models.analysis_task import ReviewIssue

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


def generate_report(issues: list[ReviewIssue]) -> str:
    if not issues:
        return "審查完成，沒有發現任何問題。"

    report_parts = ["# 論文審查報告\n"]

    for i, issue in enumerate(issues, start=1):
        report_parts.append(f"## 錯誤 {i}\n")

        report_parts.append(
            ANALYSIS_REPORT_TEMPLATE.format(
                rule_type=issue.rule_type,
                location=issue.location,
                explanation=issue.explanation,
                suggestion=issue.suggestion,
            ),
        )

    return "\n".join(report_parts)
