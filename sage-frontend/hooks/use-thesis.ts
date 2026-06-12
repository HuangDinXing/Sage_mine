"use client"

import { useCallback, useEffect, useMemo, useRef } from "react"

import { useTranslations } from "next-intl"

import { useThesisApi } from "@/hooks/use-thesis-api"
import { useToast } from "@/hooks/use-toast"
import { formatThesis } from "@/lib/thesis-formatter"
import { useThesisStore, useValidationStore } from "@/store"
import type { Thesis, ThesisUpdate } from "@/types"

interface UseThesisOperationsOptions {
  thesisId?: string
  /** Schedule a silent save shortly after any unsaved change. Enable this in
   *  exactly one place (the editor provider) to avoid duplicate timers. */
  autoSave?: boolean
}

const AUTO_SAVE_DELAY = 3000

interface SaveOptions {
  contentOverride?: string
  /** Suppress toasts — used by auto-save, which reports through the
   *  save-status indicator instead. */
  silent?: boolean
}

const resolveErrorMessage = (error: unknown, fallback: string): string =>
  error instanceof Error ? error.message : fallback

// Format the markdown and push the editable fields to the API. Never send
// pdf_path — it is owned by the PDF export flow and would otherwise be
// reverted by a stale save.
const persistThesis = async (
  updateThesis: (id: string, data: ThesisUpdate) => Promise<boolean>,
  thesisId: string,
  currentThesis: Thesis,
  contentOverride?: string
): Promise<{ success: boolean; content: string }> => {
  const content = await formatThesis(contentOverride ?? currentThesis.content)
  const success = await updateThesis(thesisId, {
    title: currentThesis.title,
    content,
    abstract: currentThesis.abstract,
    acknowledgement: currentThesis.acknowledgement,
    authors: currentThesis.authors,
    keywords: currentThesis.keywords,
    references: currentThesis.references,
  })
  return { success, content }
}

export function useThesis({ thesisId, autoSave = false }: UseThesisOperationsOptions = {}) {
  const { useGetThesis, updateThesis, isUpdateLoading } = useThesisApi()
  const thesisStore = useThesisStore()
  const { currentThesis, setCurrentThesis, setHasUnsavedChanges, setContent, setSaveStatus } =
    thesisStore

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

  // Read the latest state inside the callback (instead of closing over it)
  // so handleSave stays referentially stable across keystrokes — consumers
  // like the CodeMirror keymap don't need to rebuild on every content change.
  const isBusy = isUpdateLoading || isLoading

  const handleSave = useCallback(
    async (options: SaveOptions = {}): Promise<boolean> => {
      const { contentOverride, silent = false } = options
      const { currentThesis, hasUnsavedChanges } = useThesisStore.getState()

      // Auto-save reports through the save-status indicator; manual saves
      // additionally raise a toast.
      const fail = (title: string, description: string): false => {
        setSaveStatus("error")
        if (!silent) {
          toast({ title, description, variant: "destructive" })
        }
        return false
      }

      const finalize = (formattedContent: string): void => {
        if (silent) {
          // Auto-save must not touch the editor: writing the formatted text
          // back would move the cursor mid-typing, and edits made while the
          // request was in flight must stay marked as unsaved (the next
          // auto-save cycle picks them up).
          if (useThesisStore.getState().currentThesis === currentThesis) {
            setHasUnsavedChanges(false)
          }
          return
        }
        updateContent(formattedContent)
        setHasUnsavedChanges(false)
      }

      if (currentThesis == null || thesisId == null || isBusy || !hasUnsavedChanges) {
        return false
      }

      if (useValidationStore.getState().hasErrors) {
        return fail(tToasts("validationErrorTitle"), tToasts("fixValidationErrorsDescription"))
      }

      setSaveStatus("saving")

      try {
        const { success, content } = await persistThesis(
          updateThesis,
          thesisId,
          currentThesis,
          contentOverride
        )

        if (!success) {
          return fail(tToasts("errorTitle"), tToasts("saveThesisFailedDescription"))
        }

        finalize(content)
        setSaveStatus("saved")
        return true
      } catch (error) {
        console.error("Save error:", error)
        return fail(tToasts("errorTitle"), resolveErrorMessage(error, tToasts("unknownError")))
      }
    },
    [
      thesisId,
      isBusy,
      toast,
      tToasts,
      updateThesis,
      updateContent,
      setHasUnsavedChanges,
      setSaveStatus,
    ]
  )

  const handleSaveRef = useRef(handleSave)
  handleSaveRef.current = handleSave

  // Auto-save: any unsaved change (content or metadata) schedules a silent
  // save after a short pause. Each further edit replaces currentThesis,
  // which resets the timer — a classic trailing debounce. When a save was
  // skipped because a request was in flight, the isBusy flip re-arms it.
  const { hasUnsavedChanges } = thesisStore
  useEffect(() => {
    if (!autoSave || !hasUnsavedChanges || isBusy) return

    const timer = setTimeout(() => {
      handleSaveRef.current({ silent: true })
    }, AUTO_SAVE_DELAY)

    return () => clearTimeout(timer)
  }, [autoSave, hasUnsavedChanges, isBusy, currentThesis])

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
