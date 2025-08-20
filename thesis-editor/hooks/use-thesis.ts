"use client"

import { useCallback, useEffect, useMemo } from "react"

import { useThesisApi } from "@/hooks/use-thesis-api"
import { useToast } from "@/hooks/use-toast"
import { formatThesis } from "@/lib/thesis-formatter"
import { useThesisStore, useValidationStore } from "@/store"

interface UseThesisOperationsOptions {
  thesisId?: string
}

export function useThesis({ thesisId }: UseThesisOperationsOptions = {}) {
  const { useGetThesis, updateThesis, isUpdateLoading } = useThesisApi()
  const thesisStore = useThesisStore()
  const { currentThesis, setCurrentThesis, setHasUnsavedChanges, setContent, hasUnsavedChanges } =
    thesisStore
  const { hasErrors } = useValidationStore()

  const { toast } = useToast()

  const { data, error, isLoading } = useGetThesis(thesisId ?? "")

  // Load thesis data when it changes from API
  useEffect(() => {
    if (data != null) {
      setCurrentThesis(data)
    }
  }, [data, setCurrentThesis])

  const updateContent = useCallback(
    (newContent: string) => {
      setContent(newContent)
    },
    [setContent]
  )

  const handleSave = useCallback(async (): Promise<boolean> => {
    if (
      currentThesis == null ||
      thesisId == null ||
      isUpdateLoading ||
      isLoading ||
      !hasUnsavedChanges
    ) {
      return false
    }

    if (hasErrors) {
      toast({
        title: "Validation Error",
        description: "Please fix validation errors before saving.",
        variant: "destructive",
      })
      return false
    }

    try {
      const formattedContent = await formatThesis(currentThesis.content)
      const success = await updateThesis(thesisId, { ...currentThesis, content: formattedContent })

      updateContent(formattedContent)

      if (!success) {
        toast({
          title: "Error",
          description: "Failed to save thesis",
          variant: "destructive",
        })
        return false
      }

      setHasUnsavedChanges(false)

      toast({
        title: "Success",
        description: "Thesis saved successfully",
      })
      return true
    } catch (error) {
      console.error("Save error:", error)
      toast({
        title: "Error",
        description: error instanceof Error ? error.message : "Unknown error occurred",
        variant: "destructive",
      })
      return false
    }
  }, [
    currentThesis,
    thesisId,
    isUpdateLoading,
    isLoading,
    hasUnsavedChanges,
    hasErrors,
    toast,
    updateThesis,
    updateContent,
    setHasUnsavedChanges,
  ])

  // Computed loading state
  const combinedIsLoading = useMemo(
    () => isUpdateLoading || isLoading,
    [isUpdateLoading, isLoading]
  )

  return {
    ...thesisStore,

    thesis: currentThesis,
    isLoading: combinedIsLoading,
    error,

    updateContent,

    handleSave,
  }
}
