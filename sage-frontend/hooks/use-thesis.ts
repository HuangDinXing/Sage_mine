"use client"

import { useCallback, useEffect, useMemo } from "react"

import { useTranslations } from "next-intl"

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

  const tToasts = useTranslations("toasts")
  const { toast } = useToast()

  const { data, error, isLoading } = useGetThesis(thesisId ?? "")

  // Load thesis data when it changes from API.
  // Skip while there are unsaved local edits — a background revalidation
  // must not overwrite content the user is still typing.
  useEffect(() => {
    if (data != null && !useThesisStore.getState().hasUnsavedChanges) {
      setCurrentThesis(data)
    }
  }, [data, setCurrentThesis])

  const updateContent = useCallback(
    (newContent: string) => {
      setContent(newContent)
    },
    [setContent]
  )

  const isSaveBlocked = isUpdateLoading || isLoading || !hasUnsavedChanges

  const handleSave = useCallback(async (contentOverride?: string): Promise<boolean> => {
    if (currentThesis == null || thesisId == null || isSaveBlocked) {
      return false
    }

    if (hasErrors) {
      toast({
        title: tToasts("validationErrorTitle"),
        description: tToasts("fixValidationErrorsDescription"),
        variant: "destructive",
      })
      return false
    }

    try {
      const formattedContent = await formatThesis(contentOverride ?? currentThesis.content)
      updateContent(formattedContent)
      // Send only editable fields — never pdf_path, which is owned by the
      // PDF export flow and would otherwise be reverted by a stale save.
      const success = await updateThesis(thesisId, {
        title: currentThesis.title,
        content: formattedContent,
        abstract: currentThesis.abstract,
        acknowledgement: currentThesis.acknowledgement,
        authors: currentThesis.authors,
        keywords: currentThesis.keywords,
        references: currentThesis.references,
      })

      if (!success) {
        toast({
          title: tToasts("errorTitle"),
          description: tToasts("saveThesisFailedDescription"),
          variant: "destructive",
        })
        return false
      }

      setHasUnsavedChanges(false)

      toast({
        title: tToasts("successTitle"),
        description: tToasts("thesisSavedDescription"),
      })
      return true
    } catch (error) {
      console.error("Save error:", error)
      toast({
        title: tToasts("errorTitle"),
        description: error instanceof Error ? error.message : tToasts("unknownError"),
        variant: "destructive",
      })
      return false
    }
  }, [
    currentThesis,
    thesisId,
    isSaveBlocked,
    hasErrors,
    toast,
    tToasts,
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
