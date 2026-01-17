/** @type {import('@commitlint/types').UserConfig} */
module.exports = {
  extends: ["@commitlint/config-conventional"],
  rules: {
    "type-enum": [
      2,
      "always",
      [
        "feat", // 新功能
        "fix", // Bug 修復
        "docs", // 文檔變更
        "style", // 代碼格式化（不影響代碼邏輯）
        "refactor", // 重構（既不是新功能也不是Bug修復）
        "perf", // 性能優化
        "test", // 測試相關
        "chore", // 構建過程或輔助工具的變動
        "ci", // CI/CD 相關
        "build", // 構建系統或外部依賴變更
        "revert", // 回滾提交
      ],
    ],
    "type-case": [2, "always", "lower-case"],
    "type-empty": [2, "never"],
    "scope-case": [2, "always", "lower-case"],
    "subject-empty": [2, "never"],
    "subject-full-stop": [2, "never", "."],
    "header-max-length": [2, "always", 100],
    "body-leading-blank": [1, "always"],
    "footer-leading-blank": [1, "always"],
  },
}
