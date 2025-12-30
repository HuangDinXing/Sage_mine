"use client"

import { ThesisEditor } from "@/components/thesis-editor"
import { useThesisId } from "@/hooks/thesis/use-thesis-id"

export default function ThesisEditPage() {
  const thesisId = useThesisId()

  return (
    <div className="relative flex h-screen flex-col overflow-hidden">
      <ThesisEditor thesisId={thesisId} />
    </div>
  )
}
