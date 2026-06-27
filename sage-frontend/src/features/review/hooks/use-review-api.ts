"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { sendApiRequest } from "@/lib/api/client"
import type { ReviewTaskResult } from "@/types"

const PROCESSING_POLL_INTERVAL_MS = 3000

export function useReviewApi() {
  const queryClient = useQueryClient()

  const useGetReviewResult = (thesisId: string) =>
    useQuery({
      queryKey: ["review", thesisId],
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

  const triggerReviewMutation = useMutation({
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
      queryClient.invalidateQueries({ queryKey: ["review", thesisId] })
    },
    retry: false,
  })

  // Stop analysis mutation (synchronous — response contains final state)
  const stopReviewMutation = useMutation({
    mutationFn: async (thesisId: string) =>
      await sendApiRequest<ReviewTaskResult>(
        `/theses/${thesisId}/analysis/stop/`,
        { method: "POST" },
        false
      ),
    onSuccess: (data, thesisId) => {
      queryClient.setQueryData(["review", thesisId], data)
      queryClient.invalidateQueries({ queryKey: ["thesis"] })
    },
    retry: false,
  })

  // Pause analysis mutation (synchronous — response contains final state)
  const pauseReviewMutation = useMutation({
    mutationFn: async (thesisId: string) =>
      await sendApiRequest<ReviewTaskResult>(
        `/theses/${thesisId}/analysis/pause/`,
        { method: "POST" },
        false
      ),
    onSuccess: (data, thesisId) => {
      queryClient.setQueryData(["review", thesisId], data)
      queryClient.invalidateQueries({ queryKey: ["thesis"] })
    },
    retry: false,
  })

  const deleteReviewMutation = useMutation({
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
      queryClient.invalidateQueries({ queryKey: ["review", thesisId] })
    },
    retry: false,
  })

  return {
    useGetReviewResult,

    isTriggeringReview: triggerReviewMutation.isPending,
    isStoppingReview: stopReviewMutation.isPending,
    isPausingReview: pauseReviewMutation.isPending,
    isDeletingReview: deleteReviewMutation.isPending,

    triggerReviewMutation,
    stopReviewMutation,
    pauseReviewMutation,
    deleteReviewMutation,
  }
}
