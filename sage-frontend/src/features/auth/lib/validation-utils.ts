// 密碼驗證工具
export type PasswordValidationErrorKey =
  | "passwordMinLength"
  | "passwordUppercase"
  | "passwordLowercase"
  | "passwordNumber"
  | "passwordSpecial"

export interface PasswordValidationResult {
  isValid: boolean
  /** `validation` namespace 的 message keys，由呼叫端負責翻譯 */
  errors: PasswordValidationErrorKey[]
}

const MIN_PASSWORD_LENGTH = 8

export function validatePassword(password: string): PasswordValidationResult {
  const errors: PasswordValidationErrorKey[] = []

  if (password.length < MIN_PASSWORD_LENGTH) {
    errors.push("passwordMinLength")
  }

  if (!/[A-Z]/u.test(password)) {
    errors.push("passwordUppercase")
  }

  if (!/[a-z]/u.test(password)) {
    errors.push("passwordLowercase")
  }

  if (!/\d/u.test(password)) {
    errors.push("passwordNumber")
  }

  if (!/[!@#$%^&*(),.?":{}|<>]/u.test(password)) {
    errors.push("passwordSpecial")
  }

  return {
    isValid: errors.length === 0,
    errors,
  }
}

export function validateEmail(email: string): boolean {
  const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/u
  return emailRegex.test(email)
}
