"use client"

import { memo } from "react"
import { useMemo } from "react"

import { Markdown } from "@/features/thesis-editor/components/shared/markdown"
import { MermaidDiagram } from "@/features/thesis-editor/components/shared/mermaid-diagram"

interface MessageProps {
  content: string
  type: "user" | "assistant"
}

// Memoized so that streaming a reply (only the last message's content grows)
// doesn't re-run every earlier message in the log on each chunk.
const MessageBase = ({ content, type }: MessageProps) => {
  if (content === "") return null

  if (type === "user") {
    return <UserMessage content={content} />
  }

  return <AssistantMessage content={content} />
}

export const Message = memo(MessageBase)

const UserMessage = ({ content }: { content: string }) => (
  <div className="flex justify-end">
    <div className="prose rounded-lg bg-muted px-4 py-2 text-sm dark:prose-invert">{content}</div>
  </div>
)

interface MessagePart {
  type: "diagram" | "markdown"
  content: string
  // Source offset; unique within the message so it is a stable React key.
  key: string
}

// Module-level so the streaming reply (which re-renders per chunk) doesn't
// recompile this on every parse.
const DIAGRAM_BLOCK = /<diagram>([\s\S]*?)<\/diagram>/giu

// Split <diagram>...</diagram> blocks out from the surrounding markdown.
function parseDiagramBlocks(markdown: string): MessagePart[] {
  const regex = DIAGRAM_BLOCK
  regex.lastIndex = 0
  const parts: MessagePart[] = []
  let lastIndex = 0
  let match: RegExpExecArray | null
  while ((match = regex.exec(markdown)) !== null) {
    if (match.index > lastIndex) {
      parts.push({
        type: "markdown",
        content: markdown.slice(lastIndex, match.index),
        key: `md-${lastIndex}`,
      })
    }
    parts.push({ type: "diagram", content: match[1].trim(), key: `diagram-${match.index}` })
    lastIndex = regex.lastIndex
  }
  if (lastIndex < markdown.length) {
    parts.push({ type: "markdown", content: markdown.slice(lastIndex), key: `md-${lastIndex}` })
  }
  return parts
}

const AssistantMessage = ({ content }: { content: string }) => {
  const parts = useMemo(() => parseDiagramBlocks(content), [content])

  return (
    <div className="rounded-lg bg-inherit px-4 py-2 text-sm">
      {parts.map((part) =>
        part.type === "diagram" ? (
          <MermaidDiagram key={part.key} id={part.key} source={part.content} />
        ) : (
          <Markdown key={part.key} content={part.content} debounceMs={0} />
        )
      )}
    </div>
  )
}
