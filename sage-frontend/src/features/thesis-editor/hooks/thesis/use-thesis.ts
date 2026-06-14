"use client"

import { useCallback, useEffect, useRef } from "react"

import { useQueryClient } from "@tanstack/react-query"
import { useTranslations } from "next-intl"
import { useShallow } from "zustand/react/shallow"

import { useThesisApi } from "@/features/thesis-editor/hooks/thesis/use-thesis-api"
import { formatThesis } from "@/features/thesis-editor/lib/thesis-formatter"
import { useThesisStore, useValidationStore } from "@/features/thesis-editor/store"
import { useToast } from "@/hooks/use-toast"
import type { Author, Keyword, Reference, Thesis, ThesisUpdate } from "@/types"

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

// Setters accept either a new value or an updater function, so callers can
// derive from the latest cached value without reading the store directly.
type Updater<T> = T | ((prev: T) => T)
const resolve = <T>(value: Updater<T>, prev: T): T =>
  value instanceof Function ? value(prev) : value

type ThesisKey = readonly ["thesis", string]
const thesisKey = (id: string): ThesisKey => ["thesis", id]

type MutateThesis = (updater: (current: Thesis) => Thesis) => void

const resolveErrorMessage = (error: unknown, fallback: string): string =>
  error instanceof Error ? error.message : fallback

// Push the editable fields to the API. Never send pdf_path, settings, or
// metadata — those are owned by their own endpoints and would be reverted by
// a stale save.
const persistThesis = async (
  updateThesis: (id: string, data: ThesisUpdate) => Promise<boolean>,
  thesisId: string,
  thesis: Thesis,
  content: string
): Promise<boolean> =>
  await updateThesis(thesisId, {
    title: thesis.title,
    content,
    abstract: thesis.abstract,
    acknowledgement: thesis.acknowledgement,
    authors: thesis.authors,
    keywords: thesis.keywords,
    references: thesis.references,
  })

// Editable-field setters, all routed through a single cache mutator.
function useThesisSetters(mutateThesis: MutateThesis) {
  const updateContent = useCallback(
    (value: Updater<string>) => {
      mutateThesis((current) => ({ ...current, content: resolve(value, current.content) }))
    },
    [mutateThesis]
  )

  const setTitle = useCallback(
    (value: Updater<string>) => {
      mutateThesis((current) => ({ ...current, title: resolve(value, current.title) }))
    },
    [mutateThesis]
  )

  const setAbstract = useCallback(
    (value: Updater<string>) => {
      mutateThesis((current) => ({ ...current, abstract: resolve(value, current.abstract) }))
    },
    [mutateThesis]
  )

  const setAcknowledgement = useCallback(
    (value: Updater<string>) => {
      mutateThesis((current) => ({
        ...current,
        acknowledgement: resolve(value, current.acknowledgement),
      }))
    },
    [mutateThesis]
  )

  const updateAuthors = useCallback(
    (value: Updater<Author[]>) => {
      mutateThesis((current) => ({ ...current, authors: resolve(value, current.authors) }))
    },
    [mutateThesis]
  )

  const removeAuthor = useCallback(
    (id: string) => {
      updateAuthors((prev) => prev.filter((author) => author.id !== id))
    },
    [updateAuthors]
  )

  const updateKeywords = useCallback(
    (value: Updater<Keyword[]>) => {
      mutateThesis((current) => ({ ...current, keywords: resolve(value, current.keywords) }))
    },
    [mutateThesis]
  )

  const removeKeyword = useCallback(
    (id: string) => {
      updateKeywords((prev) => prev.filter((keyword) => keyword.id !== id))
    },
    [updateKeywords]
  )

  const updateReferences = useCallback(
    (value: Updater<Reference[]>) => {
      mutateThesis((current) => ({ ...current, references: resolve(value, current.references) }))
    },
    [mutateThesis]
  )

  const removeReference = useCallback(
    (id: string) => {
      updateReferences((prev) => prev.filter((reference) => reference.id !== id))
    },
    [updateReferences]
  )

  return {
    updateContent,
    setTitle,
    setAbstract,
    setAcknowledgement,
    updateAuthors,
    removeAuthor,
    updateKeywords,
    removeKeyword,
    updateReferences,
    removeReference,
  }
}

export function useThesis({ thesisId, autoSave = false }: UseThesisOperationsOptions = {}) {
  const queryClient = useQueryClient()
  const { useGetThesis, updateThesis, isUpdateLoading } = useThesisApi()
  const { data, error, isLoading } = useGetThesis(thesisId ?? "")

  const { saveStatus, lastSavedAt, hasUnsavedChanges, setSaveStatus, setHasUnsavedChanges } =
    useThesisStore(
      useShallow((state) => ({
        saveStatus: state.saveStatus,
        lastSavedAt: state.lastSavedAt,
        hasUnsavedChanges: state.hasUnsavedChanges,
        setSaveStatus: state.setSaveStatus,
        setHasUnsavedChanges: state.setHasUnsavedChanges,
      }))
    )

  const tToasts = useTranslations("toasts")
  const { toast } = useToast()

  const thesis = data ?? null

  // The query cache is the single source of truth. Edits write straight into
  // it; zustand only tracks the dirty flag and save status. Stable identity
  // (depends only on queryClient/id) keeps the CodeMirror keymap from
  // rebuilding on every keystroke.
  const mutateThesis = useCallback<MutateThesis>(
    (updater) => {
      if (thesisId == null) return
      queryClient.setQueryData<Thesis>(thesisKey(thesisId), (current) =>
        current == null ? current : updater(current)
      )
      setHasUnsavedChanges(true)
    },
    [queryClient, thesisId, setHasUnsavedChanges]
  )

  const setters = useThesisSetters(mutateThesis)

  const isBusy = isUpdateLoading || isLoading

  // Clear the dirty flag only when no edit landed while the request was in
  // flight (every edit replaces the cached object). Manual saves additionally
  // write the formatted markdown back; silent saves never touch the editor (it
  // would jump the cursor mid-typing).
  const settleSave = useCallback(
    (key: ThesisKey, before: Thesis, content: string, silent: boolean) => {
      if (queryClient.getQueryData<Thesis>(key) !== before) return
      if (!silent) {
        queryClient.setQueryData<Thesis>(key, (prev) =>
          prev == null ? prev : { ...prev, content }
        )
      }
      setHasUnsavedChanges(false)
    },
    [queryClient, setHasUnsavedChanges]
  )

  // Format + persist the editable fields, then settle the dirty/save state.
  const runSave = useCallback(
    async (
      key: ThesisKey,
      before: Thesis,
      contentOverride: string | undefined,
      silent: boolean
    ): Promise<boolean> => {
      // Auto-save reports through the save-status indicator; manual saves also
      // raise a toast.
      const fail = (title: string, description: string): false => {
        setSaveStatus("error")
        if (!silent) {
          toast({ title, description, variant: "destructive" })
        }
        return false
      }

      if (useValidationStore.getState().hasErrors) {
        return fail(tToasts("validationErrorTitle"), tToasts("fixValidationErrorsDescription"))
      }

      setSaveStatus("saving")
      try {
        const content = await formatThesis(contentOverride ?? before.content)
        const success = await persistThesis(updateThesis, before.id, before, content)
        if (!success) {
          return fail(tToasts("errorTitle"), tToasts("saveThesisFailedDescription"))
        }

        settleSave(key, before, content, silent)
        setSaveStatus("saved")
        return true
      } catch (saveError) {
        console.error("Save error:", saveError)
        return fail(tToasts("errorTitle"), resolveErrorMessage(saveError, tToasts("unknownError")))
      }
    },
    [updateThesis, settleSave, toast, tToasts, setSaveStatus]
  )

  const handleSave = useCallback(
    async (options: SaveOptions = {}): Promise<boolean> => {
      const { contentOverride, silent = false } = options
      if (thesisId == null || isBusy || !hasUnsavedChanges) return false

      const key = thesisKey(thesisId)
      const before = queryClient.getQueryData<Thesis>(key)
      if (before == null) return false

      return await runSave(key, before, contentOverride, silent)
    },
    [thesisId, isBusy, hasUnsavedChanges, queryClient, runSave]
  )

  const handleSaveRef = useRef(handleSave)
  handleSaveRef.current = handleSave

  // Auto-save: any unsaved change schedules a silent save after a short pause.
  // Each edit replaces the cached thesis (new `data` identity), which resets
  // the timer — a trailing debounce. A skipped save (request in flight) re-arms
  // when isBusy flips back.
  useEffect(() => {
    if (!autoSave || !hasUnsavedChanges || isBusy) return

    const timer = setTimeout(() => {
      handleSaveRef.current({ silent: true })
    }, AUTO_SAVE_DELAY)

    return () => clearTimeout(timer)
  }, [autoSave, hasUnsavedChanges, isBusy, data])

  return {
    thesis,
    // Backwards-compatible alias for consumers that still read currentThesis.
    currentThesis: thesis,
    isLoading: isBusy,
    error,

    saveStatus,
    lastSavedAt,
    hasUnsavedChanges,
    setSaveStatus,
    setHasUnsavedChanges,

    ...setters,

    handleSave,
  }
}
