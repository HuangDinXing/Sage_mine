"use client"

import { create } from "zustand"

export type SaveStatus = "idle" | "saving" | "saved" | "error"

// The persisted thesis lives in the TanStack Query cache (the single source of
// truth — see hooks/use-thesis). This store only holds save/sync UI state.
export interface ThesisState {
  saveStatus: SaveStatus
  lastSavedAt: number | null
  hasUnsavedChanges: boolean

  setSaveStatus: (status: SaveStatus) => void
  setHasUnsavedChanges: (hasChanges: boolean) => void
}

export const useThesisStore = create<ThesisState>()((set) => ({
  saveStatus: "idle",
  lastSavedAt: null,
  hasUnsavedChanges: false,

  setSaveStatus: (status) => {
    set(
      status === "saved" ? { saveStatus: status, lastSavedAt: Date.now() } : { saveStatus: status }
    )
  },

  setHasUnsavedChanges: (hasChanges) => {
    set({ hasUnsavedChanges: hasChanges })
  },
}))
