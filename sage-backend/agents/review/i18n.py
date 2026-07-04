from enum import StrEnum

from schemas import Language

_LANGUAGE_LABEL_MAP = {
    Language.EN: "English (en)",
    Language.ZH_TW: "Traditional Chinese (繁體中文)",
}


def resolve_language_label(language: Language) -> str:
    """Get the prompt-facing label for a language, falling back to ZH_TW."""
    return _LANGUAGE_LABEL_MAP.get(language, _LANGUAGE_LABEL_MAP[Language.ZH_TW])


class ErrorKey(StrEnum):
    UNKNOWN_LOCATION = "unknown_location"
    RECURSION_EXCEEDED_EXPLANATION = "recursion_exceeded_explanation"
    RECURSION_EXCEEDED_SUGGESTION = "recursion_exceeded_suggestion"
    ANALYSIS_FAILED_EXPLANATION = "analysis_failed_explanation"
    ANALYSIS_FAILED_SUGGESTION = "analysis_failed_suggestion"
    RATE_LIMITED_EXPLANATION = "rate_limited_explanation"
    QUOTA_EXHAUSTED_EXPLANATION = "quota_exhausted_explanation"
    QUOTA_EXHAUSTED_SUGGESTION = "quota_exhausted_suggestion"
    CLIENT_ERROR_EXPLANATION = "client_error_explanation"
    SERVER_ERROR_EXPLANATION = "server_error_explanation"
    SERVER_ERROR_SUGGESTION = "server_error_suggestion"
    TIMEOUT_EXPLANATION = "timeout_explanation"
    TIMEOUT_SUGGESTION = "timeout_suggestion"


_MESSAGES: dict[tuple[ErrorKey, Language], str] = {
    (ErrorKey.UNKNOWN_LOCATION, Language.ZH_TW): "未知位置",
    (ErrorKey.UNKNOWN_LOCATION, Language.EN): "Unknown location",
    (ErrorKey.RECURSION_EXCEEDED_EXPLANATION, Language.ZH_TW): (
        "此規則檢查的範圍太大,超出了 Agent 執行次數的上限。"
    ),
    (ErrorKey.RECURSION_EXCEEDED_EXPLANATION, Language.EN): (
        "This rule check exceeded the agent execution limit due to its scope."
    ),
    (ErrorKey.RECURSION_EXCEEDED_SUGGESTION, Language.ZH_TW): (
        "建議縮小規則檢查的範圍(例如:限定特定章節或段落)或將此規則拆分為多個較小的規則。"
    ),
    (ErrorKey.RECURSION_EXCEEDED_SUGGESTION, Language.EN): (
        "Consider narrowing the rule scope (e.g., limit to specific chapters) "
        "or splitting this rule into smaller rules."
    ),
    (ErrorKey.ANALYSIS_FAILED_EXPLANATION, Language.ZH_TW): (
        "規則分析失敗,無法提供詳細資訊。"
    ),
    (ErrorKey.ANALYSIS_FAILED_EXPLANATION, Language.EN): (
        "Rule analysis failed. Unable to provide details."
    ),
    (ErrorKey.ANALYSIS_FAILED_SUGGESTION, Language.ZH_TW): (
        "請稍後重試或聯絡支援人員。"
    ),
    (ErrorKey.ANALYSIS_FAILED_SUGGESTION, Language.EN): (
        "Please retry later or contact support."
    ),
    (ErrorKey.RATE_LIMITED_EXPLANATION, Language.ZH_TW): (
        "規則分析因流量限制而無法完成。"
    ),
    (ErrorKey.RATE_LIMITED_EXPLANATION, Language.EN): (
        "Rule analysis could not be completed due to rate limiting."
    ),
    (ErrorKey.QUOTA_EXHAUSTED_EXPLANATION, Language.ZH_TW): (
        "API 額度已用盡(帳戶餘額不足或已達每日配額上限),此規則的分析已中止。"
    ),
    (ErrorKey.QUOTA_EXHAUSTED_EXPLANATION, Language.EN): (
        "The API quota is exhausted (insufficient account credit or the "
        "daily quota cap was reached); analysis of this rule was aborted."
    ),
    (ErrorKey.QUOTA_EXHAUSTED_SUGGESTION, Language.ZH_TW): (
        "請檢查您的方案與帳單設定,或等待每日配額重置後再重新執行審查。"
    ),
    (ErrorKey.QUOTA_EXHAUSTED_SUGGESTION, Language.EN): (
        "Check your plan and billing settings, or wait for the daily quota "
        "to reset, then rerun the review."
    ),
    (ErrorKey.CLIENT_ERROR_EXPLANATION, Language.ZH_TW): (
        "未知的用戶端錯誤導致規則分析失敗。"
    ),
    (ErrorKey.CLIENT_ERROR_EXPLANATION, Language.EN): (
        "Rule analysis failed due to an unknown client error."
    ),
    (ErrorKey.SERVER_ERROR_EXPLANATION, Language.ZH_TW): (
        "模型服務暫時無法回應(伺服器錯誤),此規則的分析已中止。"
    ),
    (ErrorKey.SERVER_ERROR_EXPLANATION, Language.EN): (
        "The model service was temporarily unavailable (server error); "
        "analysis of this rule was aborted."
    ),
    (ErrorKey.SERVER_ERROR_SUGGESTION, Language.ZH_TW): (
        "此為服務暫時性故障,請稍後重新執行審查。"
    ),
    (ErrorKey.SERVER_ERROR_SUGGESTION, Language.EN): (
        "This is a transient service failure. Please rerun the review later."
    ),
    (ErrorKey.TIMEOUT_EXPLANATION, Language.ZH_TW): (
        "此規則檢查超過時間上限 ({timeout} 秒),已自動中止。"
    ),
    (ErrorKey.TIMEOUT_EXPLANATION, Language.EN): (
        "This rule check exceeded the time limit ({timeout} seconds) and was aborted."
    ),
    (ErrorKey.TIMEOUT_SUGGESTION, Language.ZH_TW): (
        "建議縮小規則檢查的範圍或簡化規則。"
    ),
    (ErrorKey.TIMEOUT_SUGGESTION, Language.EN): (
        "Consider narrowing the rule scope or simplifying the rule."
    ),
}


def get_message(key: ErrorKey, language: Language, **kwargs: object) -> str:
    """Get a localized error message, falling back to ZH_TW if not found."""
    template = _MESSAGES.get(
        (key, language),
        _MESSAGES.get((key, Language.ZH_TW), key),
    )
    return template.format(**kwargs) if kwargs else template
