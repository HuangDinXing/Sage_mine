"use client"

import { useEffect, useState } from "react"

import { Loader2, AlertCircle } from "lucide-react"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { markdownToHtml } from "@/lib/markdown"
import type { Thesis } from "@/models/thesis"
import "highlight.js/styles/github.css"
import "katex/dist/katex.min.css"

interface MarkdownPreviewProps {
  thesis: Thesis
  showMetadata?: boolean
}

export function MarkdownPreview({ thesis, showMetadata = true }: MarkdownPreviewProps) {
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

    convertMarkdown()
  }, [thesis.content])

  if (loading) {
    return (
      <div className="flex h-full items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
      </div>
    )
  }

  return (
    <div className="h-full overflow-auto p-6">
      {error ? (
        <Alert className="mb-4" variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>Error</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}

      {showMetadata ? (
        <div className="mb-8 border-b pb-4">
          {thesis.title ? <h1 className="mb-4 text-2xl font-bold">{thesis.title}</h1> : null}

          {thesis.authors.some(author => author.name) && (
            <div className="mb-4">
              <h2 className="mb-2 text-lg font-semibold">Authors</h2>
              <ul className="list-disc pl-5">
                {thesis.authors.map(
                  author =>
                    author.name && (
                      <li key={author.id}>
                        {author.name}
                        {author.email ? ` (${author.email})` : null}
                      </li>
                    )
                )}
              </ul>
            </div>
          )}

          {thesis.keywords.some(keyword => keyword.value) && (
            <div className="mb-4">
              <h2 className="mb-2 text-lg font-semibold">Keywords</h2>
              <div className="flex flex-wrap gap-2">
                {thesis.keywords.map(
                  keyword =>
                    keyword.value && (
                      <span key={keyword.id} className="rounded-md bg-muted px-2 py-1 text-sm">
                        {keyword.value}
                      </span>
                    )
                )}
              </div>
            </div>
          )}
        </div>
      ) : null}

      <div
        dangerouslySetInnerHTML={{ __html: html }}
        className="prose max-w-none dark:prose-invert"
      />

      {showMetadata && thesis.references.some(ref => ref.citation) ? (
        <div className="mt-8 border-t pt-4">
          <h2 className="mb-2 text-lg font-semibold">References</h2>
          <ol className="list-decimal pl-5">
            {thesis.references.map(
              reference =>
                reference.citation && (
                  <li key={reference.id} className="mb-2">
                    {reference.citation}
                  </li>
                )
            )}
          </ol>
        </div>
      ) : null}
    </div>
  )
}
