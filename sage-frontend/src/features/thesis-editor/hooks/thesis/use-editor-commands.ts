import { useCallback } from "react"

import type { ReactCodeMirrorRef } from "@uiw/react-codemirror"

export interface InsertOptions {
  wrapSelection?: boolean
  cursorOffset?: number
}

export interface EditorCommands {
  insertContent: (content: string, options?: InsertOptions) => void
}

interface CursorContext {
  selectedText: string
  shouldWrapSelection: boolean
  cursorOffset?: number
}

const calculateCursorPosition = (from: number, content: string, ctx: CursorContext): number => {
  const { selectedText, shouldWrapSelection, cursorOffset } = ctx
  if (cursorOffset !== undefined) {
    return shouldWrapSelection ? from + content.indexOf("{}") + cursorOffset : from + cursorOffset
  }

  if (shouldWrapSelection) {
    const placeholderIndex = content.indexOf("{}")
    return placeholderIndex === -1
      ? from + content.length
      : from + placeholderIndex + selectedText.length
  }

  return from + content.replace("{}", "").length
}

export const useEditorCommands = (
  editorRef: React.RefObject<ReactCodeMirrorRef | null>
): EditorCommands => {
  const insertContent = useCallback(
    (content: string, options: InsertOptions = {}) => {
      const view = editorRef.current?.view
      if (view == null) return

      const { from, to } = view.state.selection.main
      const selectedText = view.state.doc.sliceString(from, to)

      const shouldWrapSelection = (options.wrapSelection ?? false) && selectedText.trim().length > 0
      const textToInsert = shouldWrapSelection
        ? content.replace("{}", selectedText)
        : content.replace("{}", "")

      const finalCursorPosition = calculateCursorPosition(from, content, {
        selectedText,
        shouldWrapSelection,
        cursorOffset: options.cursorOffset,
      })

      view.dispatch({
        changes: { from, to, insert: textToInsert },
        selection: { anchor: finalCursorPosition },
      })

      view.focus()
    },
    [editorRef]
  )

  return { insertContent }
}
