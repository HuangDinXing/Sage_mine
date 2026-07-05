from schemas import Language
from schemas.review_task import ReviewIssue

_REPORT_TEMPLATES: dict[Language, dict[str, str]] = {
    Language.ZH_TW: {
        "no_issues": "審查完成，沒有發現任何問題。",
        "title": "# 論文審查報告\n",
        "issue_heading": "## 錯誤 {index}\n",
        "issue_body": """
### **錯誤類型:**
{rule_type}

### **錯誤位置:**
{location}

### **錯誤解釋:**
{explanation}

### **修改建議:**
{suggestion}

---
""",
    },
    Language.EN: {
        "no_issues": "Review completed; no issues were found.",
        "title": "# Thesis Review Report\n",
        "issue_heading": "## Issue {index}\n",
        "issue_body": """
### **Rule violated:**
{rule_type}

### **Location:**
{location}

### **Explanation:**
{explanation}

### **Suggestion:**
{suggestion}

---
""",
    },
}


def generate_report(
    issues: list[ReviewIssue],
    language: Language = Language.ZH_TW,
) -> str:
    template = _REPORT_TEMPLATES.get(language, _REPORT_TEMPLATES[Language.ZH_TW])

    if not issues:
        return template["no_issues"]

    report_parts = [template["title"]]

    for i, issue in enumerate(issues, start=1):
        report_parts.append(template["issue_heading"].format(index=i))

        report_parts.append(
            template["issue_body"].format(
                rule_type=issue.rule_type,
                location=issue.location,
                explanation=issue.explanation,
                suggestion=issue.suggestion,
            ),
        )

    return "\n".join(report_parts)
