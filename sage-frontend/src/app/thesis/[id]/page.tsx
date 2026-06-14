"use client"

import { useThesisId } from "@/features/thesis-editor"
import { ThesisEditor } from "@/features/thesis-editor/components"

export default function ThesisEditPage() {
  const thesisId = useThesisId()

  return <ThesisEditor thesisId={thesisId} />
}
