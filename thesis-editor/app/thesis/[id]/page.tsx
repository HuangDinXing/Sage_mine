"use client"

import { MarkdownEditor } from "@/components/markdown-editor"
import { Button } from "@/components/ui/button"
import { useThesis } from "@/hooks/use-thesis"
import { ArrowLeft } from "lucide-react"
import Link from "next/link"
import { useParams } from "next/navigation"

export default function ThesisEditPage() {
  const params = useParams()
  const thesisId = params.id as string
  const { getThesis } = useThesis()

  // Get thesis data
  const { data: thesis, isLoading, error } = getThesis(thesisId)

  // Loading state
  if (isLoading) {
    return (
      <div className="relative flex h-screen flex-col overflow-hidden">
        {/* Simplified header for loading state */}
        <div className="relative flex w-full items-center gap-2 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60 p-2">
          <Link href="/">
            <Button variant="ghost" size="sm" className="gap-2">
              <ArrowLeft className="h-4 w-4" />
              Back to List
            </Button>
          </Link>
          <div className="flex-1 min-w-0 mr-4">
            <div className="h-5 bg-muted rounded animate-pulse w-48"></div>
          </div>
        </div>
        <div className="flex-1 flex items-center justify-center">
          <div className="text-center space-y-4">
            <div className="animate-spin h-8 w-8 border-2 border-primary border-t-transparent rounded-full mx-auto"></div>
            <p className="text-muted-foreground">Loading thesis...</p>
          </div>
        </div>
      </div>
    )
  }

  // Error state
  if (error) {
    return (
      <div className="relative flex h-screen flex-col overflow-hidden">
        {/* Simplified header for error state */}
        <div className="relative flex w-full items-center gap-2 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60 p-2">
          <Link href="/">
            <Button variant="ghost" size="sm" className="gap-2">
              <ArrowLeft className="h-4 w-4" />
              Back to List
            </Button>
          </Link>
          <div className="flex-1 min-w-0 mr-4">
            <span className="text-sm font-medium text-destructive">Error loading thesis</span>
          </div>
        </div>
        <div className="flex-1 flex items-center justify-center">
          <div className="text-center space-y-4">
            <div className="text-destructive text-lg font-semibold">Failed to load thesis</div>
            <p className="text-muted-foreference">
              {error instanceof Error ? error.message : "Unknown error occurred"}
            </p>
            <Link href="/">
              <Button>Return to List</Button>
            </Link>
          </div>
        </div>
      </div>
    )
  }

  // Success state - render editor
  return (
    <div className="relative flex h-screen flex-col overflow-hidden">
      {/* Markdown Editor with integrated header */}
      <MarkdownEditor thesisId={thesisId} />
    </div>
  )
}
