"use client"

import { useState, useEffect, useCallback } from "react"
import { useDebounce } from "@/hooks/use-debounce"
import { useToast } from "@/hooks/use-toast"

export function useAutosave(content: string, saveInterval = 2000, enabled = true) {
  const [lastSavedContent, setLastSavedContent] = useState(content)
  const [hasUnsavedChanges, setHasUnsavedChanges] = useState(false)
  const debouncedContent = useDebounce(content, saveInterval)
  const { toast } = useToast()

  // Check for unsaved changes
  useEffect(() => {
    setHasUnsavedChanges(content !== lastSavedContent)
  }, [content, lastSavedContent])

  // Auto-save effect
  useEffect(() => {
    if (enabled && debouncedContent && debouncedContent !== lastSavedContent) {
      handleAutoSave()
    }
  }, [debouncedContent, enabled])

  // Auto-save function
  const handleAutoSave = useCallback(() => {
    // Simulate saving to server or localStorage
    localStorage.setItem("markdown-editor-content", content)
    setLastSavedContent(content)

    // Show subtle toast notification
    toast({
      title: "Auto-saved",
      description: "Your changes have been automatically saved.",
      duration: 2000,
    })
  }, [content, toast])

  // Manual save function
  const handleManualSave = useCallback(() => {
    // Simulate saving to server or localStorage
    localStorage.setItem("markdown-editor-content", content)
    setLastSavedContent(content)
    setHasUnsavedChanges(false)

    toast({
      title: "Document saved",
      description: "Your document has been saved successfully.",
    })
  }, [content, toast])

  return {
    hasUnsavedChanges,
    handleAutoSave,
    handleManualSave,
    lastSavedContent,
  }
}
