"use client"

import { useState, useCallback } from "react"
import type { EditorHistoryState } from "@/config/app-config"

export function useEditorHistory(initialContent: string) {
  const [history, setHistory] = useState<EditorHistoryState>({
    past: [],
    present: initialContent,
    future: [],
  })

  const updateContent = useCallback((newContent: string) => {
    setHistory(prev => ({
      past: [...prev.past, prev.present],
      present: newContent,
      future: [],
    }))
  }, [])

  const undo = useCallback(() => {
    setHistory(prev => {
      if (prev.past.length === 0) return prev
      const newPast = [...prev.past]
      const newPresent = newPast.pop() as string
      return {
        past: newPast,
        present: newPresent,
        future: [prev.present, ...prev.future],
      }
    })
  }, [])

  const redo = useCallback(() => {
    setHistory(prev => {
      if (prev.future.length === 0) return prev
      const newFuture = [...prev.future]
      const newPresent = newFuture.shift() as string
      return {
        past: [...prev.past, prev.present],
        present: newPresent,
        future: newFuture,
      }
    })
  }, [])

  return {
    content: history.present,
    updateContent,
    undo,
    redo,
    canUndo: history.past.length > 0,
    canRedo: history.future.length > 0,
    history,
  }
}
