"use client"

import { useCallback, useEffect, useState } from "react"

import { DiffEditor } from "@/components/thesis-editor/diff/diff-editor"
import type { Part } from "@/hooks/use-diff"
import { useThesis } from "@/hooks/use-thesis"
import { convertOperationsToParts } from "@/lib/operations-converter"
import { useEditorStore, useThesisStore } from "@/store"

export const OptimizeView = () => {
  const { currentThesis } = useThesisStore()
  const { pendingOperations, clearOperations } = useEditorStore()
  const [operationsParts, setOperationsParts] = useState<Part[] | null>(null)
  const [error, setError] = useState<string | null>(null)
  const { updateContent } = useThesis()

  const { handleLeftSideChange: handleModeChange } = useEditorStore()

  const complete = useCallback(
    (content: string) => {
      updateContent(content)
      clearOperations()
      handleModeChange("editor")
    },
    [updateContent, clearOperations, handleModeChange]
  )

  const cancel = useCallback(() => {
    clearOperations()
    handleModeChange("editor")
  }, [clearOperations, handleModeChange])

  // 處理從 store 傳入的 operations
  useEffect(() => {
    if (pendingOperations && currentThesis?.content) {
      try {
        const parts = convertOperationsToParts(currentThesis.content, pendingOperations)
        setOperationsParts(parts)
        setError(null)
      } catch (err) {
        console.error("Failed to convert operations to parts:", err)
        setError("Failed to process optimization results")
      }
    } else {
      setOperationsParts(null)
    }
  }, [pendingOperations, currentThesis?.content])

  const handleCancel = () => {
    cancel()
    setOperationsParts(null)
    setError(null)
  }

  const handleComplete = (content: string) => {
    complete(content)
    setOperationsParts(null)
    setError(null)
  }

  if (!currentThesis) {
    return <div>No thesis selected</div>
  }

  if (error) {
    return <div>Error: {error}</div>
  }

  return (
    <DiffEditor
      operationsParts={operationsParts}
      optimizedContent=""
      originContent={currentThesis.content}
      onCancel={handleCancel}
      onComplete={handleComplete}
    />
  )
}
