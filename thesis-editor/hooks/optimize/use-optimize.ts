"use client"

import { sendApiRequest } from "@/lib/api/client"
import { useMutation } from "@tanstack/react-query"
import { useCallback } from "react"
import { useEditorStore } from "../../store"
import { useThesis } from "../use-thesis"

export const useOptimize = (thesisId: string) => {
  const {
    mutateAsync,
    data: content,
    isPending: isLoading,
    error,
    reset,
  } = useMutation({
    mutationFn: async (id: string) => {
      return await sendApiRequest<string>(`/theses/${id}/optimize`, {
        method: "POST",
      })
    },
  })

  const { updateContent } = useThesis()

  const { handleLeftSideChange: handleModeChange } = useEditorStore()

  const optimize = useCallback(async () => {
    reset()

    try {
      return await mutateAsync(thesisId)
    } catch (err) {
      console.error("Optimization failed:", err)
      throw err
    }
  }, [thesisId, mutateAsync, reset])

  const complete = useCallback(
    (content: string) => {
      updateContent(content)
      handleModeChange("edit")
    },
    [updateContent, handleModeChange]
  )

  const cancel = useCallback(() => {
    handleModeChange("edit")
  }, [handleModeChange])

  return {
    // State
    content,
    isLoading,
    error,

    // Actions
    optimize,
    complete,
    cancel,
  }
}
