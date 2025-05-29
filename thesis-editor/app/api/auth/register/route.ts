import { errorResponse, forwardApiRequest } from "@/lib/api/server"
import { validateEmail, validatePassword } from "@/lib/validation-utils"
import type { User } from "@/types/auth"

export async function POST(request: Request) {
  const { username, email, password } = await request.json()

  if (!email) {
    return errorResponse("Email is required")
  }

  if (!password) {
    return errorResponse("Password is required")
  }

  if (!username) {
    return errorResponse("Username is required")
  }

  if (!validateEmail(email)) {
    return errorResponse("Invalid email format")
  }

  const passwordValidation = validatePassword(password)
  if (!passwordValidation.isValid) {
    return errorResponse(passwordValidation.errors.join("; "))
  }

  return await forwardApiRequest<User>("/auth/register", {
    method: "POST",
    data: { email, password, username },
  })
}
