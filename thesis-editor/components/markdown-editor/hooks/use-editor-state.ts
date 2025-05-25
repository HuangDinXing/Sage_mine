"use client"

import { useCallback, useState } from "react"

import type { EditorMode, PreviewTab } from "@/config/app-config"

import { EDITOR_CONSTANTS } from "../constants"

import type { MarkdownEditorState } from "../types"

export function useEditorState() {
  const [state, setState] = useState<MarkdownEditorState>({
    activeTab: "markdown",
    editorMode: "edit",
    isChangingMode: false,
    isChangingTab: false,
    isAiOptimizeMode: false,
  })

  const setActiveTab = useCallback((tab: PreviewTab) => {
    setState(prev => ({ ...prev, activeTab: tab }))
  }, [])

  const setEditorMode = useCallback((mode: EditorMode) => {
    setState(prev => ({ ...prev, editorMode: mode }))
  }, [])

  const setIsChangingMode = useCallback((isChanging: boolean) => {
    setState(prev => ({ ...prev, isChangingMode: isChanging }))
  }, [])

  const setIsChangingTab = useCallback((isChanging: boolean) => {
    setState(prev => ({ ...prev, isChangingTab: isChanging }))
  }, [])

  const handleModeChange = useCallback(
    (mode: EditorMode) => {
      setIsChangingMode(true)
      setTimeout(() => {
        setEditorMode(mode)
        setIsChangingMode(false)
      }, EDITOR_CONSTANTS.MODE_CHANGE_DELAY)
    },
    [setIsChangingMode, setEditorMode]
  )

  const handleTabChange = useCallback(
    (tab: PreviewTab) => {
      setIsChangingTab(true)
      setTimeout(() => {
        setActiveTab(tab)
        setIsChangingTab(false)
      }, EDITOR_CONSTANTS.TAB_CHANGE_DELAY)
    },
    [setIsChangingTab, setActiveTab]
  )

  const toggleAiOptimizeMode = useCallback(() => {
    setState(prev => ({ ...prev, isAiOptimizeMode: !prev.isAiOptimizeMode }))
  }, [])

  return {
    ...state,
    handleModeChange,
    handleTabChange,
    toggleAiOptimizeMode,
  }
}
