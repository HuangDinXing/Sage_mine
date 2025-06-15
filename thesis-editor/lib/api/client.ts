// 客戶端 API 工具 - 可在瀏覽器和服務端使用
import { buildFetchOptions, handleApiError, handleApiResponse, HTTP_STATUS, joinUrl } from "./core"

import type { APIError, ApiRequestOptions } from "./core"

export async function sendApiRequest<Response = unknown, Body = unknown>(
  url: string,
  options: ApiRequestOptions<Response, Body> = {},
  notify: boolean = false
): Promise<Response> {
  const { onSuccess } = options

  try {
    const fetchOptions: RequestInit = buildFetchOptions(options)
    const fullUrl = new URL(joinUrl("/api", url), window.location.origin)
    const response = await fetch(fullUrl.href, fetchOptions)

    const result = await handleApiResponse<Response>(response, onSuccess)

    if (notify && result.message != null && result.message.trim() !== "") {
      await notifySuccessMessage(result.message)
    }

    return result.data
  } catch (error: unknown) {
    const apiError = handleApiError(error)

    if (notify) {
      await notifyErrorMessage(apiError)
    }

    if (apiError.status === HTTP_STATUS.UNAUTHORIZED) {
      const { useRouter } = await import("next/navigation")
      const router = useRouter()
      router.push("/login")
    }

    throw apiError
  }
}

async function notifySuccessMessage(message: string): Promise<void> {
  const isServer = typeof window === "undefined"

  if (isServer) {
    return
  }

  // 動態導入 toast，避免服務端執行時出錯
  const { toast } = await import("@/hooks/use-toast")
  toast({
    title: "通知",
    description: message,
  })
}

async function notifyErrorMessage(error: APIError): Promise<void> {
  const isServer = typeof window === "undefined"
  if (isServer) {
    return
  }

  // 動態導入 toast，避免服務端執行時出錯
  const { toast } = await import("@/hooks/use-toast")
  toast({
    title: "錯誤",
    description: error.message,
    variant: "destructive",
  })
}

// 重新導出核心
export { API_CONFIG, APIError, HTTP_STATUS } from "./core"
