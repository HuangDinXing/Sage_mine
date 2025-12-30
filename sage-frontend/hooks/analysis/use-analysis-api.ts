"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { sendApiRequest } from "@/lib/api/client"
import type { AnalysisTaskResult } from "@/types"

export function useAnalysisApi() {
  const queryClient = useQueryClient()

  // Query for analysis result by thesis ID
  const useGetAnalysisResult = (thesisId: string) =>
    useQuery({
      queryKey: ["analysis", thesisId],
      queryFn: async () =>
        await sendApiRequest<AnalysisTaskResult>(`/theses/${thesisId}/analysis`, {
          method: "GET",
        }),
      enabled: Boolean(thesisId),
      retry: false,
    })

  // Trigger analysis mutation
  const triggerAnalysisMutation = useMutation({
    mutationFn: async (thesisId: string) =>
      await sendApiRequest<AnalysisTaskResult>(
        `/theses/${thesisId}/analysis`,
        {
          method: "POST",
        },
        false
      ),
    onSuccess: (_, thesisId) => {
      // Invalidate thesis list to update analysis_task field
      queryClient.invalidateQueries({ queryKey: ["thesis"] })
      queryClient.invalidateQueries({ queryKey: ["analysis", thesisId] })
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
      // Invalidate thesis list to update analysis_task field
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
    isDeletingAnalysis: deleteAnalysisMutation.isPending,

    // Raw mutations
    triggerAnalysisMutation,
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
