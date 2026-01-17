/** @type {import('eslint').Linter.Config} */
module.exports = {
  extends: ["./.eslintrc.js"],
  rules: {
    // 在開發過程中可以暫時放鬆的規則
    "no-console": "warn", // 允許 console.log 用於調試
    "@typescript-eslint/no-explicit-any": "warn", // 在開發時允許 any 類型
    "@typescript-eslint/no-unsafe-assignment": "warn",
    "@typescript-eslint/no-unsafe-member-access": "warn",
    "@typescript-eslint/no-unsafe-call": "warn",
    "@typescript-eslint/no-unsafe-return": "warn",
    "react/jsx-no-bind": "warn", // 在開發時允許綁定
    "no-magic-numbers": "off", // 在開發時關閉魔術數字檢查
    complexity: ["warn", 20], // 在開發時提高複雜度限制
    "max-statements": ["warn", 40], // 在開發時提高語句數量限制
  },
}
