import {
  buildFetchOptions,
  createApiEndpoint,
  handleApiError,
  handleApiResponse,
  HTTP_STATUS,
} from "@/lib/api/core"
import { useAuthStore } from "@/store/auth-store"

import type { APIError, ApiRequestOptions } from "./core"

const getAuthToken = (): string | null => useAuthStore.getState().token

const clearAuth = (): void => useAuthStore.getState().clearAuth()

export const sendApiRequest = async <Response = unknown, Body = unknown>(
  url: string,
  options: ApiRequestOptions<Response, Body> = {},
  notify: boolean = false
): Promise<Response> => {
  options.token ??= getAuthToken() ?? undefined

  try {
    const result = await performApiRequest(url, options)

    if (notify && shouldNotifySuccess(result.message)) {
      await notifySuccessMessage(result.message!)
    }

    return result.data
  } catch (error: unknown) {
    return await handleRequestError(error, notify)
  }
}

async function performApiRequest<Response, Body>(
  url: string,
  options: ApiRequestOptions<Response, Body>
): Promise<{ data: Response; message: string | null }> {
  const fetchOptions = buildFetchOptions(options)
  const response = await fetch(createApiEndpoint(url), fetchOptions)

  return await handleApiResponse<Response>(response, options.onSuccess)
}

async function handleRequestError(error: unknown, notify: boolean): Promise<never> {
  const apiError = handleApiError(error)

  if (notify) {
    await notifyErrorMessage(apiError)
  }

  if (apiError.status === HTTP_STATUS.UNAUTHORIZED) {
    await handleUnauthorizedError()
  }

  throw apiError
}

const shouldNotifySuccess = (message: string | null): boolean =>
  message != null && message.trim() !== ""

async function handleUnauthorizedError(): Promise<void> {
  clearAuth()
  const router = (await import("next/navigation")).useRouter()
  router.push("/login")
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
