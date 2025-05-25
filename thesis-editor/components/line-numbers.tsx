"use client"

import type React from "react"
import { useRef, useEffect, useState } from "react"

import { cn } from "@/lib/utils"

interface LineNumbersProps {
  content: string
  className?: string
  editorRef: React.RefObject<HTMLTextAreaElement>
}

export function LineNumbers({ content, className, editorRef }: LineNumbersProps) {
  const [lineCount, setLineCount] = useState(1)
  const [scrollTop, setScrollTop] = useState(0)
  const lineNumbersRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const lines = content.split("\n").length
    setLineCount(lines)
  }, [content])

  useEffect(() => {
    const editor = editorRef.current
    if (!editor) return

    const handleEditorScroll = () => {
      if (editor) {
        setScrollTop(editor.scrollTop)
        if (lineNumbersRef.current) {
          lineNumbersRef.current.scrollTop = editor.scrollTop
        }
      }
    }

    editor.addEventListener("scroll", handleEditorScroll)
    return () => {
      editor.removeEventListener("scroll", handleEditorScroll)
    }
  }, [editorRef])

  return (
    <div
      ref={lineNumbersRef}
      className={cn(
        "font-mono text-xs text-muted-foreground select-none pr-2 text-right overflow-hidden",
        className
      )}
      style={{ scrollTop }}
    >
      {Array.from({ length: lineCount }).map((_, i) => (
        <div key={i} className="h-[21px] leading-[21px]">
          {i + 1}
        </div>
      ))}
    </div>
  )
}
