// 服務端 API 工具 - 只能在 Next.js 服務端使用
import { cookies } from "next/headers"
import { NextResponse } from "next/server"

import type { ApiResponse } from "@/types/api"

import {
  API_CONFIG,
  buildFetchOptions,
  handleApiError,
  handleApiResponse,
  HTTP_STATUS,
  joinUrl,
} from "./core"

import type { ApiRequestOptions } from "./core"

// 重新導出客戶端工具
export { API_CONFIG, APIError, HTTP_STATUS, sendApiRequest } from "./client"

// Cookie 管理工具
export const cookieUtils = {
  async set(name: string, value: string, maxAge?: number): Promise<void> {
    const cookieStore = await cookies()
    const cookieOptions = {
      name,
      value,
      httpOnly: true,
      path: "/",
      maxAge: maxAge ?? API_CONFIG.cookieMaxAge,
      secure: process.env.NODE_ENV === "production",
      sameSite: "strict" as const,
    }
    cookieStore.set(cookieOptions)
  },

  async get(name: string): Promise<string | undefined> {
    const cookieStore = await cookies()
    return cookieStore.get(name)?.value
  },

  async delete(name: string): Promise<void> {
    const cookieStore = await cookies()
    cookieStore.delete({
      name,
      path: "/",
      secure: process.env.NODE_ENV === "production",
      sameSite: "strict" as const,
    })
  },
}

export async function forwardApiRequest<Response = unknown, Body = unknown>(
  url: string,
  options: ApiRequestOptions<Response, Body> = {}
): Promise<NextResponse<ApiResponse>> {
  const { onSuccess } = options

  options.token = options.token ?? (await cookieUtils.get(API_CONFIG.cookieName))

  try {
    const fetchOptions = buildFetchOptions(options)
    const fullUrl = new URL(joinUrl("/api", url), API_CONFIG.baseUrl)
    const response = await fetch(fullUrl.href, fetchOptions)

    const result = await handleApiResponse<Response>(response, onSuccess)

    return successResponse(result)
  } catch (error) {
    const apiError = handleApiError(error)

    if (apiError.status === HTTP_STATUS.UNAUTHORIZED) {
      // 如果未授權，清除 cookie 並返回 401
      await cookieUtils.delete(API_CONFIG.cookieName)
    }

    const result: ApiResponse = { data: null, message: apiError.message }

    return NextResponse.json(result, { status: apiError.status })
  }
}

export const successResponse = <T>(
  response: ApiResponse<T>,
  status: number = HTTP_STATUS.OK
): NextResponse<ApiResponse<T>> => NextResponse.json(response, { status })

export const errorResponse = (
  message: string,
  status: number = HTTP_STATUS.BAD_REQUEST
): NextResponse<ApiResponse<null>> =>
  NextResponse.json(
    {
      data: null,
      message,
    },
    { status }
  )
