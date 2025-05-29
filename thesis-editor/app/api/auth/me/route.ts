import {
  API_CONFIG,
  cookieUtils,
  errorResponse,
  forwardApiRequest,
  HTTP_STATUS,
} from "@/lib/api/server"
import type { User } from "@/types/auth"

export async function GET() {
  const token = (await cookieUtils.get(API_CONFIG.cookieName)) ?? null

  if (token == null || token.trim() === "") {
    return errorResponse("Not authenticated", HTTP_STATUS.UNAUTHORIZED)
  }

  return await forwardApiRequest<User>("/auth/me", {
    method: "GET",
    token,
  })
}
