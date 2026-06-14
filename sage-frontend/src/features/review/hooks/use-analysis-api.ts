"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { sendApiRequest } from "@/lib/api/client"
import type { ReviewTaskResult } from "@/types"

const PROCESSING_POLL_INTERVAL_MS = 3000

export function useAnalysisApi() {
  const queryClient = useQueryClient()

  // Query for analysis result by thesis ID
  const useGetAnalysisResult = (thesisId: string) =>
    useQuery({
      queryKey: ["analysis", thesisId],
      queryFn: async () =>
        await sendApiRequest<ReviewTaskResult>(`/theses/${thesisId}/analysis`, {
          method: "GET",
        }),
      enabled: Boolean(thesisId),
      retry: false,
      refetchInterval: (query) => {
        const status = query.state.data?.status
        return status === "processing" ? PROCESSING_POLL_INTERVAL_MS : false
      },
    })

  // Trigger analysis mutation
  const triggerAnalysisMutation = useMutation({
    mutationFn: async (thesisId: string) =>
      await sendApiRequest<ReviewTaskResult>(
        `/theses/${thesisId}/analysis`,
        {
          method: "POST",
        },
        false
      ),
    onSuccess: (_, thesisId) => {
      // Invalidate thesis list to update review_task field
      queryClient.invalidateQueries({ queryKey: ["thesis"] })
      queryClient.invalidateQueries({ queryKey: ["analysis", thesisId] })
    },
    retry: false,
  })

  // Stop analysis mutation (synchronous — response contains final state)
  const stopAnalysisMutation = useMutation({
    mutationFn: async (thesisId: string) =>
      await sendApiRequest<ReviewTaskResult>(
        `/theses/${thesisId}/analysis/stop/`,
        { method: "POST" },
        false
      ),
    onSuccess: (data, thesisId) => {
      queryClient.setQueryData(["analysis", thesisId], data)
      queryClient.invalidateQueries({ queryKey: ["thesis"] })
    },
    retry: false,
  })

  // Pause analysis mutation (synchronous — response contains final state)
  const pauseAnalysisMutation = useMutation({
    mutationFn: async (thesisId: string) =>
      await sendApiRequest<ReviewTaskResult>(
        `/theses/${thesisId}/analysis/pause/`,
        { method: "POST" },
        false
      ),
    onSuccess: (data, thesisId) => {
      queryClient.setQueryData(["analysis", thesisId], data)
      queryClient.invalidateQueries({ queryKey: ["thesis"] })
    },
    retry: false,
  })

  // Delete analysis result mutation
  const deleteAnalysisMutation = useMutation({
    mutationFn: async (thesisId: string) =>
      await sendApiRequest<null>(
        `/theses/${thesisId}/analysis`,
        {
          method: "DELETE",
        },
        false
      ),
    onSuccess: (_, thesisId) => {
      // Invalidate thesis list to update review_task field
      queryClient.invalidateQueries({ queryKey: ["thesis"] })
      queryClient.invalidateQueries({ queryKey: ["analysis", thesisId] })
    },
    retry: false,
  })

  return {
    // Data queries
    useGetAnalysisResult,

    // Loading states
    isTriggeringAnalysis: triggerAnalysisMutation.isPending,
    isStoppingAnalysis: stopAnalysisMutation.isPending,
    isPausingAnalysis: pauseAnalysisMutation.isPending,
    isDeletingAnalysis: deleteAnalysisMutation.isPending,

    // Raw mutations
    triggerAnalysisMutation,
    stopAnalysisMutation,
    pauseAnalysisMutation,
    deleteAnalysisMutation,
  }
}

// Helper to extract error message from API error
export const getErrorMessage = (error: unknown): string => {
  if (error != null && typeof error === "object" && "message" in error) {
    return String(error.message)
  }
  return "發生未知錯誤"
}
