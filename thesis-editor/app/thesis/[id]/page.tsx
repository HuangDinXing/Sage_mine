"use client"

import { useParams } from "next/navigation"

import { ThesisEditor } from "@/components/thesis-editor"

export default function ThesisEditPage() {
  const params = useParams()
  const thesisId = typeof params.id === "string" ? params.id : ""

  return (
    <div className="relative flex h-screen flex-col overflow-hidden">
      <ThesisEditor thesisId={thesisId} />
    </div>
  )
}
