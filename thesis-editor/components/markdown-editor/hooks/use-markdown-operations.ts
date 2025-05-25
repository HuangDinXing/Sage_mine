"use client"

import { useCallback } from "react"

import { EDITOR_CONSTANTS } from "../constants"

interface UseMarkdownOperationsProps {
  content: string
  textareaRef: React.RefObject<HTMLTextAreaElement | null>
  updateContent: (content: string) => void
}

export function useMarkdownOperations({
  content,
  textareaRef,
  updateContent,
}: UseMarkdownOperationsProps) {
  const insertMarkdown = useCallback(
    (prefix: string, suffix = "") => {
      const textarea = textareaRef.current
      if (!textarea) return

      const start = textarea.selectionStart
      const end = textarea.selectionEnd
      const selectedText = content.substring(start, end)
      const newText =
        content.substring(0, start) + prefix + selectedText + suffix + content.substring(end)

      updateContent(newText)

      // Set cursor position after the operation
      setTimeout(() => {
        textarea.focus()
        if (selectedText) {
          // If text was selected, maintain the selection with the new formatting
          textarea.setSelectionRange(start + prefix.length, end + prefix.length)
        } else {
          // If no text was selected, place cursor after the prefix
          const newPosition = start + prefix.length
          textarea.setSelectionRange(newPosition, newPosition)
        }
      }, EDITOR_CONSTANTS.CURSOR_POSITION_DELAY)
    },
    [content, textareaRef, updateContent]
  )

  const handleImageInsert = useCallback(
    (markdownText: string) => {
      const textarea = textareaRef.current
      if (!textarea) return

      const start = textarea.selectionStart
      const newText = content.substring(0, start) + markdownText + content.substring(start)

      updateContent(newText)

      // Set cursor position after the inserted image markdown
      setTimeout(() => {
        textarea.focus()
        textarea.setSelectionRange(start + markdownText.length, start + markdownText.length)
      }, EDITOR_CONSTANTS.CURSOR_POSITION_DELAY)
    },
    [content, textareaRef, updateContent]
  )

  return {
    insertMarkdown,
    handleImageInsert,
  }
}
