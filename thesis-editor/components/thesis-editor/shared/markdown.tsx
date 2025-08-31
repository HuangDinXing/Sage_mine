import { useCallback, useEffect, useRef, useState } from "react"

import { renderMarkdown } from "@/lib/markdown"

interface MarkdownProps {
  content: string
  debounce?: number
}

const DEFAULT_DEBOUNCE = 500 //ms

export const Markdown = ({ content, debounce = DEFAULT_DEBOUNCE }: MarkdownProps) => {
  const [html, setHtml] = useState("")
  const timer = useRef<NodeJS.Timeout | null>(null)

  const updateMarkdown = useCallback(
    async (content: string) => {
      setHtml(await renderMarkdown(content))
    },
    [setHtml]
  )

  useEffect(() => {
    if (timer.current) clearTimeout(timer.current)

    if (debounce > 0) {
      timer.current = setTimeout(() => {
        updateMarkdown(content)
      }, debounce)
    } else {
      updateMarkdown(content)
    }

    return () => {
      if (timer.current) clearTimeout(timer.current)
    }
  }, [content, updateMarkdown, debounce])

  if (html === "") return null

  return (
    <div
      // eslint-disable-next-line react/no-danger
      dangerouslySetInnerHTML={{ __html: html }}
      className="markdown-content prose dark:prose-invert"
    />
  )
}
