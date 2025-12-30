import {
  buildFetchOptions,
  createApiEndpoint,
  handleApiError,
  handleApiResponse,
  HTTP_STATUS,
} from "@/lib/api/core"
import { useAuthStore } from "@/store/auth-store"

import { notifyErrorMessage, notifySuccessMessage } from "./notifications"

import type { ApiRequestOptions } from "./core"

export const sendApiRequest = async <Response = unknown, Body = unknown>(
  url: string,
  options: ApiRequestOptions<Response, Body> = {},
  notify: boolean = false
): Promise<Response> => {
  const normalizedUrl = url.endsWith("/") ? url : `${url}/`

  options.token ??= useAuthStore.getState().token ?? undefined

  try {
    const result = await performApiRequest(normalizedUrl, options)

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
  const { clearAuth } = useAuthStore.getState()
  clearAuth()

  // Avoid calling React hooks (e.g., useRouter) outside of components.
  // Dispatch a global event so a client component can handle SPA navigation
  // using `useRouter()`. Also fall back to a full page redirect for safety.
  if (typeof window !== "undefined") {
    try {
      window.dispatchEvent(new CustomEvent("unauthorized"))
    } catch {
      // ignore if CustomEvent isn't supported
    }

    // Use replace to avoid polluting browser history.
    window.location.replace("/login")
  }
}
