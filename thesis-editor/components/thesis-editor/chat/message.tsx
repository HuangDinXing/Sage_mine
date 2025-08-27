"use client"

import ReactMarkdown from "react-markdown"
import rehypeHighlight from "rehype-highlight"
import rehypeKatex from "rehype-katex"
import remarkGfm from "remark-gfm"
import remarkMath from "remark-math"

import { MermaidDiagram } from "@/components/thesis-editor/shared/mermaid-diagram"

interface MessageProps {
  content: string
  type: "user" | "assistant"
}

export const Message = ({ content, type }: MessageProps) => {
  if (!content) return null

  if (type === "user") {
    return <UserMessage content={content} />
  }

  return <AssistantMessage content={content} />
}

export const UserMessage = ({ content }: { content: string }) => (
  <div className="flex justify-end">
    <div className="prose rounded-lg bg-muted px-4 py-2 text-sm dark:prose-invert">{content}</div>
  </div>
)

// 解析 <diagram>...</diagram>，分割出 mermaid 與一般 markdown
function parseDiagramBlocks(markdown: string) {
  const regex = /<diagram>([\s\S]*?)<\/diagram>/giu
  const parts: Array<{ type: "diagram" | "markdown"; content: string }> = []
  let lastIndex = 0
  let match: RegExpExecArray | null
  while ((match = regex.exec(markdown)) !== null) {
    if (match.index > lastIndex) {
      parts.push({ type: "markdown", content: markdown.slice(lastIndex, match.index) })
    }
    parts.push({ type: "diagram", content: match[1].trim() })
    lastIndex = regex.lastIndex
  }
  if (lastIndex < markdown.length) {
    parts.push({ type: "markdown", content: markdown.slice(lastIndex) })
  }
  return parts
}

export const AssistantMessage = ({ content }: { content: string }) => (
  <div className="rounded-lg bg-inherit px-4 py-2 text-sm">
    {parseDiagramBlocks(content).map((part, idx) => {
      if (part.type === "diagram") {
        return <MermaidDiagram key={`diagram-${idx}`} id={`diagram-${idx}`} source={part.content} />
      }
      return (
        <div key={`md-${idx}`} className="markdown-content prose dark:prose-invert">
          <ReactMarkdown
            rehypePlugins={[rehypeKatex, rehypeHighlight]}
            remarkPlugins={[remarkGfm, remarkMath]}
          >
            {part.content}
          </ReactMarkdown>
        </div>
      )
    })}
  </div>
)
