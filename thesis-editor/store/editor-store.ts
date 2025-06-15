"use client"

import type { LeftSideTab, RightSideTab } from "@/config/app-config"
import { create } from "zustand"

export interface EditorState {
  // UI State
  rightSideTab: RightSideTab
  leftSideTab: LeftSideTab
  isChangingMode: boolean
  isChangingTab: boolean

  // Actions
  setRightSideMode: (tab: RightSideTab) => void
  setLeftSideMode: (mode: LeftSideTab) => void
  setIsLeftSideChanging: (isChanging: boolean) => void
  setIsRightSideChanging: (isChanging: boolean) => void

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
  isAiOptimizeMode: false,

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
