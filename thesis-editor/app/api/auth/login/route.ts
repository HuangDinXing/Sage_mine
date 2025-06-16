import { API_CONFIG, cookieUtils, forwardApiRequest } from "@/lib/api/server"
import type { LoginResponse } from "@/types/auth"

export const POST = async (request: Request) =>
  await forwardApiRequest<LoginResponse>("/auth/login", {
    method: "POST",
    data: await request.json(),
    onSuccess: async result => {
      await cookieUtils.set(API_CONFIG.cookieName, result.data.access_token)
    },
  })
