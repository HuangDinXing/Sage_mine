"use client"

import { QueryClient } from "@tanstack/react-query"

import { APIError, HTTP_STATUS } from "../api/core"

const MAX_RETRY_COUNT = 3
const MILLISECONDS_PER_SECOND = 1000
const SECONDS_PER_MINUTE = 60
const STALE_TIME_MINUTES = 5

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: MILLISECONDS_PER_SECOND * SECONDS_PER_MINUTE * STALE_TIME_MINUTES, // 5 minutes
      refetchOnWindowFocus: false,
      retry: (failureCount, error) => {
        if (error instanceof APIError && error.status === HTTP_STATUS.UNAUTHORIZED) {
          return false
        }

        return failureCount < MAX_RETRY_COUNT
      },
    },
    mutations: {
      retry: false,
    },
  },
})
