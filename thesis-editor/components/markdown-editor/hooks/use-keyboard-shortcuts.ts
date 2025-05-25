"use client"

import { useCallback, useEffect } from "react"

import { MARKDOWN_FORMATS, MARKDOWN_SHORTCUTS } from "../constants"

interface UseKeyboardShortcutsProps {
  editorMode: string
  textareaRef: React.RefObject<HTMLTextAreaElement | null>
  insertMarkdown: (prefix: string, suffix?: string) => void
  handleManualSave: () => void
  undo: () => void
  redo: () => void
}

export function useKeyboardShortcuts({
  editorMode,
  textareaRef,
  insertMarkdown,
  handleManualSave,
  undo,
  redo,
}: UseKeyboardShortcutsProps) {
  const handleUndoRedo = useCallback(
    (e: KeyboardEvent) => {
      if (e.key === MARKDOWN_SHORTCUTS.UNDO && !e.shiftKey) {
        e.preventDefault()
        undo()
      } else if (e.key === MARKDOWN_SHORTCUTS.REDO && e.shiftKey) {
        e.preventDefault()
        redo()
      }
    },
    [undo, redo]
  )

  const handleFormattingShortcuts = useCallback(
    (e: KeyboardEvent) => {
      const formatMap: Record<string, () => void> = {
        [MARKDOWN_SHORTCUTS.BOLD]: () =>
          insertMarkdown(MARKDOWN_FORMATS.BOLD.prefix, MARKDOWN_FORMATS.BOLD.suffix),
        [MARKDOWN_SHORTCUTS.ITALIC]: () =>
          insertMarkdown(MARKDOWN_FORMATS.ITALIC.prefix, MARKDOWN_FORMATS.ITALIC.suffix),
        [MARKDOWN_SHORTCUTS.HEADING_1]: () => insertMarkdown(MARKDOWN_FORMATS.HEADING_1.prefix),
        [MARKDOWN_SHORTCUTS.HEADING_2]: () => insertMarkdown(MARKDOWN_FORMATS.HEADING_2.prefix),
        [MARKDOWN_SHORTCUTS.HEADING_3]: () => insertMarkdown(MARKDOWN_FORMATS.HEADING_3.prefix),
        [MARKDOWN_SHORTCUTS.LINK]: () =>
          insertMarkdown(MARKDOWN_FORMATS.LINK.prefix, MARKDOWN_FORMATS.LINK.suffix),
        [MARKDOWN_SHORTCUTS.BLOCKQUOTE]: () => insertMarkdown(MARKDOWN_FORMATS.BLOCKQUOTE.prefix),
        [MARKDOWN_SHORTCUTS.CODE]: () =>
          insertMarkdown(MARKDOWN_FORMATS.CODE.prefix, MARKDOWN_FORMATS.CODE.suffix),
      }

      if (e.key in formatMap) {
        e.preventDefault()
        formatMap[e.key]()
      }
    },
    [insertMarkdown]
  )

  const handleTextareaShortcuts = useCallback(
    (e: KeyboardEvent) => {
      if (e.key === MARKDOWN_SHORTCUTS.SAVE) {
        e.preventDefault()
        handleManualSave()
        return
      }

      if (e.key === MARKDOWN_SHORTCUTS.LIST) {
        e.preventDefault()
        if (e.shiftKey) {
          insertMarkdown(MARKDOWN_FORMATS.ORDERED_LIST.prefix)
        } else {
          insertMarkdown(MARKDOWN_FORMATS.LIST.prefix)
        }
        return
      }

      handleUndoRedo(e)
      handleFormattingShortcuts(e)
    },
    [handleManualSave, insertMarkdown, handleUndoRedo, handleFormattingShortcuts]
  )

  const handleKeyDown = useCallback(
    (e: KeyboardEvent) => {
      // Only process shortcuts when in edit mode and not in a dialog
      if (
        editorMode !== "edit" ||
        ((e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) &&
          e.target !== textareaRef.current)
      ) {
        return
      }

      const isModifierPressed = e.ctrlKey || e.metaKey

      if (!isModifierPressed) return

      // Handle shortcuts for textarea only
      if (e.target === textareaRef.current) {
        handleTextareaShortcuts(e)
      }

      // Global shortcuts (work anywhere)
      if (e.key === MARKDOWN_SHORTCUTS.HELP) {
        e.preventDefault()
        // Toggle keyboard shortcuts dialog
        const helpButton = document.querySelector(
          '[aria-label="Keyboard Shortcuts"]'
        ) as HTMLButtonElement | null
        if (helpButton) {
          helpButton.click()
        }
      }
    },
    [editorMode, textareaRef, handleTextareaShortcuts]
  )

  useEffect(() => {
    document.addEventListener("keydown", handleKeyDown)
    return () => {
      document.removeEventListener("keydown", handleKeyDown)
    }
  }, [handleKeyDown])
}
