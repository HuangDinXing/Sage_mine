import { API_CONFIG, cookieUtils, errorResponse, forwardApiRequest } from "@/lib/api/server"
import { validateEmail } from "@/lib/validation-utils"
import type { LoginResponse } from "@/types/auth"

export async function POST(request: Request) {
  const { email, password } = await request.json()

  if (!email || !password) {
    return errorResponse("Email and password are required")
  }

  // 驗證 email 格式
  if (!validateEmail(email)) {
    return errorResponse("Invalid email format")
  }

  return await forwardApiRequest<LoginResponse>("/auth/login", {
    method: "POST",
    data: { email, password },
    onSuccess: async result => {
      await cookieUtils.set(API_CONFIG.cookieName, result.data.access_token)
    },
  })
}
