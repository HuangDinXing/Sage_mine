"use client"

import { KeywordsForm } from "@/components/thesis-editor/metadata/keywords-form"
import { useThesisDataContext } from "@/components/thesis-editor/providers"

export function KeywordsMode() {
  const { thesis } = useThesisDataContext()

  if (!thesis) {
    return (
      <div className="h-full flex-1 overflow-auto p-4">
        <div className="mx-auto max-w-3xl py-12 text-center">
          <p className="text-muted-foreground">No thesis loaded</p>
        </div>
      </div>
    )
  }

  return (
    <div className="h-full flex-1 overflow-auto p-4">
      <div className="mx-auto max-w-3xl space-y-6">
        <KeywordsForm />
      </div>
    </div>
  )
}
