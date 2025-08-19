"use client"

import { useCallback, useEffect, useMemo, useState } from "react"

import { standardKeymap } from "@codemirror/commands"
import { markdown } from "@codemirror/lang-markdown"
import { githubDark, githubLight } from "@uiw/codemirror-theme-github"
import { EditorView, keymap } from "@uiw/react-codemirror"
import { Check, RotateCw, X } from "lucide-react"
import { useTheme } from "next-themes"
import CodeMirrorMerge from "react-codemirror-merge"

import { ActionButton } from "@/components/ui/action-button"
import { useThesis } from "@/hooks/use-thesis"
import { applyOperationsToContent } from "@/lib/operations-converter"
import { useEditorStore } from "@/store"

const createEditorTheme = () =>
  EditorView.theme({
    ".cm-content, .cm-editor, .cm-line, .cm-scroller": {
      fontSize: "13px",
      fontFamily: "'Monaco', 'Menlo', 'Ubuntu Mono', 'Consolas', 'source-code-pro', monospace",
      lineHeight: "2",
    },
    ".cm-editor": {
      width: "100%",
      height: "100%",
    },
    ".cm-gutters": {
      minWidth: "48px",
    },
    ".cm-content": {
      whiteSpace: "pre-wrap",
      wordBreak: "break-word",
      overflowWrap: "anywhere",
      width: "calc(100% - 48px)",
      marginLeft: "0",
    },
    ".cm-line": {
      wordBreak: "break-word",
      overflowWrap: "anywhere",
    },
    ".cm-scroller": {
      overflowX: "hidden",
      width: "100%",
    },
    ".cm-lineNumbers": {
      minWidth: "40px",
      color: "var(--muted-foreground)",
    },
  })

export const DiffEditor = () => {
  const { updateContent, currentThesis } = useThesis()
  const {
    handleLeftSideChange: handleModeChange,
    pendingOperations,
    clearOperations,
  } = useEditorStore()

  const [original, setOriginal] = useState(currentThesis?.content ?? "")
  const modified = useMemo(() => {
    if (!pendingOperations) return original

    const result = applyOperationsToContent(original, pendingOperations)

    setCurrentContent(result)

    return result
  }, [original, pendingOperations])

  const [currentContent, setCurrentContent] = useState(modified)

  const handleModifiedChange = (value: string) => {
    setCurrentContent(value)
  }

  const handleSave = useCallback(() => {
    updateContent(currentContent)
    handleModeChange("editor")
    clearOperations()
  }, [updateContent, currentContent, handleModeChange, clearOperations])

  const handleCancel = useCallback(() => {
    handleModeChange("editor")
    clearOperations()
  }, [clearOperations, handleModeChange])

  const handleReset = useCallback(() => {
    setCurrentContent(modified)
  }, [modified])

  const { resolvedTheme } = useTheme()

  const extensions = [
    markdown(),
    createEditorTheme(),
    keymap.of([...standardKeymap]),
    EditorView.lineWrapping,
  ]

  const theme = resolvedTheme === "dark" ? githubDark : githubLight

  useEffect(() => {
    if (currentThesis) {
      setOriginal(currentThesis.content)
    }
  }, [currentThesis])

  return (
    <div className="flex h-full flex-col">
      <DiffToolbar onCancel={handleCancel} onReset={handleReset} onSave={handleSave} />
      <div className="flex h-full flex-col overflow-auto">
        <CodeMirrorMerge
          gutter
          highlightChanges
          destroyRerender={false}
          orientation="a-b"
          revertControls="a-to-b"
          theme={theme}
          collapseUnchanged={{
            margin: 3,
            minSize: 4,
          }}
        >
          <CodeMirrorMerge.Original readOnly extensions={extensions} value={original} />
          <CodeMirrorMerge.Modified
            editable
            extensions={extensions}
            value={currentContent}
            onChange={(value, _) => handleModifiedChange(value)}
          />
        </CodeMirrorMerge>
      </div>
    </div>
  )
}

interface DiffHeaderProps {
  onSave: () => void
  onCancel: () => void
  onReset: () => void
}

const DiffToolbar = ({ onSave, onCancel, onReset }: DiffHeaderProps) => (
  <div className="flex flex-1 items-center justify-end gap-2 border-b p-2">
    <ActionButton icon={<RotateCw className="h-4 w-4" />} label="Reset" onClick={onReset} />
    <ActionButton icon={<X className="h-4 w-4" />} label="Cancel" onClick={onCancel} />
    <ActionButton icon={<Check className="h-4 w-4" />} label="Save" onClick={onSave} />
  </div>
)
