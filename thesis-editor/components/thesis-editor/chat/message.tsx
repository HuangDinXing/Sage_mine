"use client"

import { useEffect, useState } from "react"

import { markdownToHtml } from "@/lib/markdown"
import { cn } from "@/lib/utils"
import "highlight.js/styles/github.css"
import "katex/dist/katex.min.css"

interface MessageProps {
  content: string
  type: "user" | "assistant"
  className?: string
}

const DEBOUNCE_DELAY = 200

export const Message = ({ content, type, className }: MessageProps) => {
  const [html, setHtml] = useState<string>("")
  const [loading, setLoading] = useState<boolean>(false)

  useEffect(() => {
    const convertMarkdown = async () => {
      if (!content) {
        setHtml("")
        return
      }

      setLoading(true)

      try {
        const convertedHtml = await markdownToHtml(content)
        setHtml(convertedHtml)
      } catch (err) {
        console.error("Error converting markdown to HTML:", err)
        setHtml(`<p>${content}</p>`) // 如果轉換失敗，顯示原始文字
      } finally {
        setLoading(false)
      }
    }

    // 添加防抖機制，避免頻繁更新
    const timer = setTimeout(convertMarkdown, DEBOUNCE_DELAY)
    return () => clearTimeout(timer)
  }, [content])

  return (
    <div className={cn("flex", type === "user" ? "justify-end" : "justify-start", className)}>
      <div
        className={cn(
          "max-w-[80%] rounded-lg px-4 py-2 text-sm",
          type === "user" ? "bg-primary" : "bg-muted"
        )}
      >
        {loading ? (
          <span className="text-muted-foreground">...</span>
        ) : (
          <div
            // eslint-disable-next-line react/no-danger
            dangerouslySetInnerHTML={{ __html: html }}
            className={cn(
              "prose prose-sm max-w-none dark:prose-invert",
              type === "user" ? "text-primary-foreground" : "text-foreground"
            )}
            style={{
              fontSize: "13px",
              fontFamily:
                "'Monaco', 'Menlo', 'Ubuntu Mono', 'Consolas', 'source-code-pro', monospace",
              lineHeight: "1.5",
            }}
          />
        )}
      </div>
    </div>
  )
}
