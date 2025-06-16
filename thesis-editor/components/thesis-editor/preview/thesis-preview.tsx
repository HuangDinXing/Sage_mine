"use client"

import { useEffect, useState } from "react"

import { AlertCircle, Loader2 } from "lucide-react"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { markdownToHtml } from "@/lib/markdown"
import type { Thesis } from "@/types"
import "highlight.js/styles/github.css"
import "katex/dist/katex.min.css"

interface ThesisPreviewProps {
  thesis: Thesis
}

export function ThesisPreview({ thesis }: ThesisPreviewProps) {
  const [html, setHtml] = useState<string>("")
  const [loading, setLoading] = useState<boolean>(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const convertMarkdown = async () => {
      if (!thesis.content) {
        setHtml("")
        return
      }

      setLoading(true)
      setError(null)

      try {
        const convertedHtml = await markdownToHtml(thesis.content)
        setHtml(convertedHtml)
      } catch (err) {
        console.error("Error converting markdown to HTML:", err)
        setError(err instanceof Error ? err.message : "An unknown error occurred")
        setHtml("<p>Error rendering markdown content</p>")
      } finally {
        setLoading(false)
      }
    }

    // 添加防抖機制，避免頻繁更新
    const timer = setTimeout(convertMarkdown, 300)
    return () => clearTimeout(timer)
  }, [thesis.content])

  if (loading) {
    return (
      <div className="flex h-full items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    )
  }

  return (
    <div className="h-full overflow-auto p-4">
      {error ? (
        <Alert className="mb-4" variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Error</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}

      <div
        dangerouslySetInnerHTML={{ __html: html }}
        className="prose max-w-none dark:prose-invert"
        style={{
          fontSize: "13px",
          fontFamily: "'Monaco', 'Menlo', 'Ubuntu Mono', 'Consolas', 'source-code-pro', monospace",
          lineHeight: "2",
        }}
      />
    </div>
  )
}
