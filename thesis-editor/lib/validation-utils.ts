// 密碼驗證工具
export interface PasswordValidationResult {
  isValid: boolean
  errors: string[]
}

const MIN_PASSWORD_LENGTH = 8

export function validatePassword(password: string): PasswordValidationResult {
  const errors: string[] = []

  if (password.length < MIN_PASSWORD_LENGTH) {
    errors.push("Password must be at least 8 characters long")
  }

  if (!/[A-Z]/u.test(password)) {
    errors.push("Password must contain at least one uppercase letter")
  }

  if (!/[a-z]/u.test(password)) {
    errors.push("Password must contain at least one lowercase letter")
  }

  if (!/\d/u.test(password)) {
    errors.push("Password must contain at least one number")
  }

  if (!/[!@#$%^&*(),.?":{}|<>]/u.test(password)) {
    errors.push("Password must contain at least one special character")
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
