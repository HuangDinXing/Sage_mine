"use client"

import { create } from "zustand"

import type { ContentModification } from "@/types/operations"

// Pending AI-suggested content modifications. While set, the editor shows
// the diff view; clearing them returns to the normal editor. Pane/view
// state lives in the URL (see hooks/thesis/use-editor-tabs).
export interface EditorState {
  pendingOperations: ContentModification[] | null

  setPendingOperations: (operations: ContentModification[] | null) => void
  triggerOptimizeView: (operations: ContentModification[]) => void
  clearOperations: () => void
}

export const useEditorStore = create<EditorState>()(set => ({
  pendingOperations: null,

  setPendingOperations: operations => {
    set({ pendingOperations: operations })
  },

  triggerOptimizeView: operations => {
    set({ pendingOperations: operations })
  },

  clearOperations: () => {
    set({ pendingOperations: null })
  },
}))
