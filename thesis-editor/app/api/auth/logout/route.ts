import { API_CONFIG, cookieUtils, successResponse } from "@/lib/api/server"

export async function POST() {
  await cookieUtils.delete(API_CONFIG.cookieName)

  return successResponse({
    data: null,
    message: "Logout successful",
  })
}
