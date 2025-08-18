"use client"

import { create } from "zustand"

import type { LeftSideTab, RightSideTab } from "@/components/thesis-editor/types"
import type { ContentModification } from "@/types/operations"

export interface EditorState {
  // UI State
  rightSideTab: RightSideTab
  leftSideTab: LeftSideTab
  isChangingMode: boolean
  isChangingTab: boolean

  // Operations State
  pendingOperations: ContentModification[] | null

  // Actions
  setRightSideMode: (tab: RightSideTab) => void
  setLeftSideMode: (mode: LeftSideTab) => void
  setIsLeftSideChanging: (isChanging: boolean) => void
  setIsRightSideChanging: (isChanging: boolean) => void

  // Operations Actions
  setPendingOperations: (operations: ContentModification[] | null) => void
  triggerOptimizeView: (operations: ContentModification[]) => void
  clearOperations: () => void

  // Higher-level actions with animations
  handleLeftSideChange: (mode: LeftSideTab) => void
  handleRightSideChange: (tab: RightSideTab) => void
}

// Animation constants
const MODE_CHANGE_DELAY = 150
const TAB_CHANGE_DELAY = 100

export const useEditorStore = create<EditorState>()((set, get) => ({
  // Initial state
  rightSideTab: "preview",
  leftSideTab: "editor",
  isChangingMode: false,
  isChangingTab: false,
  pendingOperations: null,

  // Basic setters
  setRightSideMode: tab => {
    set({ rightSideTab: tab })
  },

  setLeftSideMode: mode => {
    set({ leftSideTab: mode })
  },

  setIsLeftSideChanging: isChanging => {
    set({ isChangingMode: isChanging })
  },

  setIsRightSideChanging: isChanging => {
    set({ isChangingTab: isChanging })
  },

  // Operations setters
  setPendingOperations: operations => {
    set({ pendingOperations: operations })
  },

  triggerOptimizeView: operations => {
    const { handleLeftSideChange } = get()
    set({ pendingOperations: operations })
    handleLeftSideChange("optimize")
  },

  clearOperations: () => {
    set({ pendingOperations: null })
  },

  // Animated mode change
  handleLeftSideChange: mode => {
    const { setIsLeftSideChanging: setIsChangingMode, setLeftSideMode: setEditorMode } = get()

    setIsChangingMode(true)
    setTimeout(() => {
      setEditorMode(mode)
      setIsChangingMode(false)
    }, MODE_CHANGE_DELAY)
  },

  // Animated tab change
  handleRightSideChange: tab => {
    const { setIsRightSideChanging: setIsChangingTab, setRightSideMode: setActiveTab } = get()

    setIsChangingTab(true)
    setTimeout(() => {
      setActiveTab(tab)
      setIsChangingTab(false)
    }, TAB_CHANGE_DELAY)
  },
}))
