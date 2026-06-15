"use client"

import { createContext, useContext, useMemo } from "react"

import { useThesis } from "@/features/thesis-editor/hooks/thesis/use-thesis"

type ThesisOperations = ReturnType<typeof useThesis>

// The thesis model is one big object whose identity changes on every keystroke
// (each edit rewrites the cached thesis). Splitting the context in two keeps the
// action callbacks — which never change — on a stable provider value, so
// components that only dispatch edits (toolbar, panes) don't re-render while the
// user types. Only subscribers of the data context re-render per keystroke.
type ThesisDataValue = Pick<
  ThesisOperations,
  | "thesis"
  | "currentThesis"
  | "isLoading"
  | "error"
  | "saveStatus"
  | "lastSavedAt"
  | "hasUnsavedChanges"
>

type ThesisActionsValue = Pick<
  ThesisOperations,
  | "setSaveStatus"
  | "setHasUnsavedChanges"
  | "updateContent"
  | "setTitle"
  | "setAbstract"
  | "setAcknowledgement"
  | "updateAuthors"
  | "removeAuthor"
  | "updateKeywords"
  | "removeKeyword"
  | "updateReferences"
  | "removeReference"
  | "handleSave"
>

const ThesisDataContext = createContext<ThesisDataValue | null>(null)
const ThesisActionsContext = createContext<ThesisActionsValue | null>(null)

interface ThesisDataProviderProps {
  thesisId?: string
  children: React.ReactNode
}

export function ThesisDataProvider({ thesisId, children }: ThesisDataProviderProps) {
  const ops = useThesis({ thesisId, autoSave: true })

  // Changes on every edit (thesis identity) — subscribers re-render per keystroke.
  const data = useMemo<ThesisDataValue>(
    () => ({
      thesis: ops.thesis,
      currentThesis: ops.currentThesis,
      isLoading: ops.isLoading,
      error: ops.error,
      saveStatus: ops.saveStatus,
      lastSavedAt: ops.lastSavedAt,
      hasUnsavedChanges: ops.hasUnsavedChanges,
    }),
    [
      ops.thesis,
      ops.currentThesis,
      ops.isLoading,
      ops.error,
      ops.saveStatus,
      ops.lastSavedAt,
      ops.hasUnsavedChanges,
    ]
  )

  // Every member is a stable useCallback / store action, so this value keeps a
  // constant identity for the session: action-only subscribers never re-render.
  const actions = useMemo<ThesisActionsValue>(
    () => ({
      setSaveStatus: ops.setSaveStatus,
      setHasUnsavedChanges: ops.setHasUnsavedChanges,
      updateContent: ops.updateContent,
      setTitle: ops.setTitle,
      setAbstract: ops.setAbstract,
      setAcknowledgement: ops.setAcknowledgement,
      updateAuthors: ops.updateAuthors,
      removeAuthor: ops.removeAuthor,
      updateKeywords: ops.updateKeywords,
      removeKeyword: ops.removeKeyword,
      updateReferences: ops.updateReferences,
      removeReference: ops.removeReference,
      handleSave: ops.handleSave,
    }),
    [
      ops.setSaveStatus,
      ops.setHasUnsavedChanges,
      ops.updateContent,
      ops.setTitle,
      ops.setAbstract,
      ops.setAcknowledgement,
      ops.updateAuthors,
      ops.removeAuthor,
      ops.updateKeywords,
      ops.removeKeyword,
      ops.updateReferences,
      ops.removeReference,
      ops.handleSave,
    ]
  )

  return (
    <ThesisActionsContext.Provider value={actions}>
      <ThesisDataContext.Provider value={data}>{children}</ThesisDataContext.Provider>
    </ThesisActionsContext.Provider>
  )
}

export function useThesisData(): ThesisDataValue {
  const context = useContext(ThesisDataContext)
  if (context === null) {
    throw new Error("useThesisData must be used within a ThesisDataProvider.")
  }
  return context
}

export function useThesisActions(): ThesisActionsValue {
  const context = useContext(ThesisActionsContext)
  if (context === null) {
    throw new Error("useThesisActions must be used within a ThesisDataProvider.")
  }
  return context
}

// Backwards-compatible accessor that exposes the full model. Subscribes to both
// contexts, so it re-renders per keystroke — fine for tab-gated panes/dialogs
// that aren't mounted while the user is typing in the editor. Components on the
// hot path (editor, toolbar, top bar) use the split hooks above instead.
export function useThesisDataContext(): ThesisDataValue & ThesisActionsValue {
  return { ...useThesisData(), ...useThesisActions() }
}
