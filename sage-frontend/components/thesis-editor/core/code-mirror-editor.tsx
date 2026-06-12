"use client"

import { forwardRef, useCallback, useImperativeHandle, useMemo, useRef } from "react"

import { history, indentLess, indentMore, standardKeymap } from "@codemirror/commands"
import { markdown } from "@codemirror/lang-markdown"
import { githubDark, githubLight } from "@uiw/codemirror-theme-github"
import ReactCodeMirror, { EditorView, keymap } from "@uiw/react-codemirror"
import { useTranslations } from "next-intl"
import { useTheme } from "next-themes"

import { citationHighlighting } from "@/components/thesis-editor/extensions/citation-highlighting"
import { useAutoSave } from "@/hooks/auto-save"
import type { EditorCommands } from "@/hooks/use-editor-commands"
import { useEditorCommands } from "@/hooks/use-editor-commands"

import type { ReactCodeMirrorRef } from "@uiw/react-codemirror"

export interface CodeMirrorEditorProps {
  content: string
  onChange: (value: string) => void
  onSave: (content: string) => Promise<boolean>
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
  handleSave: (liveContent: string) => void,
  insertContent: EditorCommands["insertContent"]
) => [
  {
    key: "Ctrl-s",
    mac: "Cmd-s",
    run: (view: EditorView) => {
      // Save the live document from the view, not a possibly stale prop
      handleSave(view.state.doc.toString())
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
    const tCommon = useTranslations("common")
    const tShared = useTranslations("thesisEditor.shared")
    const editorRef = useRef<ReactCodeMirrorRef | null>(null)
    const { resolvedTheme } = useTheme()

    const { onChange: autoSaveOnChange, onBlur } = useAutoSave({
      onSave,
      defaultContent: content,
    })

    const { insertContent } = useEditorCommands(editorRef)

    const handleChange = useCallback(
      (value: string) => {
        if (isLoading) return

        onChange(value)
        autoSaveOnChange(value)
      },
      [onChange, autoSaveOnChange, isLoading]
    )

    const handleSave = useCallback(
      (liveContent: string) => {
        if (isLoading) return
        onBlur(liveContent)
      },
      [onBlur, isLoading]
    )

    const extensions = useMemo(() => {
      const editorTheme = createEditorTheme()
      const shortcuts = createKeyboardShortcuts(handleSave, insertContent)

      return [
        markdown(),
        history(),
        editorTheme,
        keymap.of([...shortcuts, ...standardKeymap]),
        EditorView.lineWrapping,
        citationHighlighting,
      ]
    }, [handleSave, insertContent])

    const theme = resolvedTheme === "dark" ? githubDark : githubLight

    useImperativeHandle(ref, () => ({ insertContent }), [insertContent])

    return (
      <div className="relative h-full w-full overflow-hidden">
        {isLoading ? (
          <div className="absolute inset-0 z-10 flex items-center justify-center bg-background/50 backdrop-blur-sm">
            <div className="flex items-center space-x-2">
              <div className="h-4 w-4 animate-spin rounded-full border-2 border-primary border-t-transparent" />
              <span className="text-sm text-muted-foreground">{tCommon("saving")}</span>
            </div>
          </div>
        ) : null}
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
          // onBlur={handleSave}
          onChange={handleChange}
        />
      </div>
    )
  }
)

CodeMirrorEditor.displayName = "CodeMirrorEditor"
