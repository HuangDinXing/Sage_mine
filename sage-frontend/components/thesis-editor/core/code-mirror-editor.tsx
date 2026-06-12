"use client"

import { forwardRef, useCallback, useImperativeHandle, useMemo, useRef } from "react"

import { history, indentLess, indentMore, standardKeymap } from "@codemirror/commands"
import { markdown } from "@codemirror/lang-markdown"
import { githubDark, githubLight } from "@uiw/codemirror-theme-github"
import ReactCodeMirror, { EditorView, keymap } from "@uiw/react-codemirror"
import { useTranslations } from "next-intl"
import { useTheme } from "next-themes"

import { citationHighlighting } from "@/components/thesis-editor/extensions/citation-highlighting"
import type { EditorCommands } from "@/hooks/use-editor-commands"
import { useEditorCommands } from "@/hooks/use-editor-commands"

import type { ReactCodeMirrorRef } from "@uiw/react-codemirror"

export interface CodeMirrorEditorProps {
  content: string
  onChange: (value: string) => void
  onSave: () => void
  className?: string
  isLoading?: boolean
}

export type CodeMirrorEditorRef = EditorCommands

const createEditorTheme = () =>
  EditorView.theme({
    ".cm-content, .cm-editor, .cm-line, .cm-scroller": {
      fontSize: "13px",
      fontFamily: "inherit",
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

const createKeyboardShortcuts = (
  handleSave: () => void,
  insertContent: EditorCommands["insertContent"]
) => [
  {
    key: "Ctrl-s",
    mac: "Cmd-s",
    run: () => {
      handleSave()
      return true
    },
  },
  {
    key: "Ctrl-b",
    mac: "Cmd-b",
    run: () => {
      insertContent("**{}**", { wrapSelection: true, cursorOffset: 2 })
      return true
    },
  },
  {
    key: "Ctrl-i",
    mac: "Cmd-i",
    run: () => {
      insertContent("_{}_", { wrapSelection: true, cursorOffset: 1 })
      return true
    },
  },
  {
    key: "Ctrl-1",
    mac: "Cmd-1",
    run: () => {
      insertContent("# ")
      return true
    },
  },
  {
    key: "Ctrl-2",
    mac: "Cmd-2",
    run: () => {
      insertContent("## ")
      return true
    },
  },
  {
    key: "Ctrl-3",
    mac: "Cmd-3",
    run: () => {
      insertContent("### ")
      return true
    },
  },
  { key: "Tab", run: indentMore },
  { key: "Shift-Tab", run: indentLess },
]

export const CodeMirrorEditor = forwardRef<CodeMirrorEditorRef, CodeMirrorEditorProps>(
  ({ content, onChange, onSave, className, isLoading = false }, ref) => {
    const tShared = useTranslations("thesisEditor.shared")
    const editorRef = useRef<ReactCodeMirrorRef | null>(null)
    const { resolvedTheme } = useTheme()

    const { insertContent } = useEditorCommands(editorRef)

    const handleChange = useCallback(
      (value: string) => {
        if (isLoading) return
        onChange(value)
      },
      [onChange, isLoading]
    )

    const extensions = useMemo(() => {
      const editorTheme = createEditorTheme()
      const shortcuts = createKeyboardShortcuts(onSave, insertContent)

      return [
        markdown(),
        history(),
        editorTheme,
        keymap.of([...shortcuts, ...standardKeymap]),
        EditorView.lineWrapping,
        citationHighlighting,
      ]
    }, [onSave, insertContent])

    const theme = resolvedTheme === "dark" ? githubDark : githubLight

    useImperativeHandle(ref, () => ({ insertContent }), [insertContent])

    return (
      <div className="relative h-full w-full overflow-hidden">
        <ReactCodeMirror
          ref={editorRef}
          className={className}
          editable={!isLoading}
          extensions={extensions}
          height="100%"
          placeholder={tShared("typeHerePlaceholder")}
          style={{ height: "100%", width: "100%" }}
          theme={theme}
          value={content}
          onChange={handleChange}
        />
      </div>
    )
  }
)

CodeMirrorEditor.displayName = "CodeMirrorEditor"
