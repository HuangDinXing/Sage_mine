"use client"

import { useEffect } from "react"

import { DiffEditor } from "@/components/thesis-editor/diff/diff-editor"
import { OptimizationError } from "@/components/thesis-editor/optimize/optimization-error"
import { OptimizationLoading } from "@/components/thesis-editor/optimize/optimization-loading"
import { useOptimize } from "@/hooks/optimize/use-optimize"
import { useThesisStore } from "@/store"

export const OptimizeView = () => {
  const { currentThesis } = useThesisStore()

  const { content, optimize, complete, cancel, isLoading, error } = useOptimize(
    currentThesis?.id ?? ""
  )

  useEffect(() => {
    if (!currentThesis || content || isLoading || error) return

    optimize()
  }, [currentThesis, content, isLoading, error, optimize])

  if (!currentThesis) {
    return <OptimizationLoading />
  }

  if (isLoading) {
    return <OptimizationLoading />
  }

  if (error || !content) {
    return (
      <OptimizationError
        error={error?.message ?? "Optimization failed"}
        onClose={cancel}
        onRetry={optimize}
      />
    )
  }

  return (
    <DiffEditor
      optimizedContent={content}
      originContent={currentThesis.content}
      onCancel={cancel}
      onComplete={complete}
    />
  )
}
