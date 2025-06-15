"use client"

import { AuthorsForm } from "@/components/thesis-editor/metadata/authors-form"
import { KeywordsForm } from "@/components/thesis-editor/metadata/keywords-form"
import { ReferencesForm } from "@/components/thesis-editor/metadata/references-form"
import { TitleForm } from "@/components/thesis-editor/metadata/title-form"
import { useThesisDataContext } from "@/components/thesis-editor/providers"

export function MetadataMode() {
  const { thesis } = useThesisDataContext()

  // Early return if no thesis
  if (!thesis) {
    return (
      <div className="h-full flex-1 overflow-auto p-4">
        <div className="mx-auto max-w-3xl space-y-6">
          <div className="py-12 text-center">
            <p className="text-muted-foreground">No thesis loaded</p>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="h-full flex-1 overflow-auto p-4">
      <div className="mx-auto max-w-3xl space-y-6">
        <TitleForm />
        <AuthorsForm />
        <KeywordsForm />
        <ReferencesForm />
      </div>
    </div>
  )
}
