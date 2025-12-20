"use client"

import { FileText } from "lucide-react"

import { Button } from "@/components/ui/button"

import { ThesisUpload } from "./thesis-upload"

interface EmptyStateProps {
  isCreateLoading: boolean
  onCreate: () => void
}

export function ThesisEmptyState({ isCreateLoading, onCreate }: EmptyStateProps) {
  const uploadTrigger = (
    <Button className="gap-2" variant="outline">
      <FileText className="h-4 w-4" />
      Upload Existing Thesis
    </Button>
  )

  return (
    <div className="space-y-4 py-12 text-center">
      <div className="mx-auto flex h-24 w-24 items-center justify-center rounded-full bg-muted">
        <FileText className="h-12 w-12 text-muted-foreground" />
      </div>
      <div className="space-y-2">
        <h3 className="text-xl font-semibold">No thesis yet</h3>
        <p className="mx-auto max-w-md text-muted-foreground">
          Start your academic journey by creating your first thesis document. You can add content,
          manage citations, and collaborate with others.
        </p>
      </div>
      <Button className="gap-2" disabled={isCreateLoading} onClick={onCreate}>
        {isCreateLoading ? "Creating..." : "Create Your First Thesis"}
      </Button>
      <ThesisUpload trigger={uploadTrigger} />
    </div>
  )
}

export default ThesisEmptyState
