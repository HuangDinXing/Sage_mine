"use client"

import { forwardRef, useCallback, useImperativeHandle, useMemo, useRef } from "react"

import { history, indentLess, indentMore, standardKeymap } from "@codemirror/commands"
import { markdown } from "@codemirror/lang-markdown"
import {
  defaultSettingsGithubDark,
  githubDarkInit,
  githubDarkStyle,
  githubLight,
} from "@uiw/codemirror-theme-github"
import ReactCodeMirror, { EditorView, keymap } from "@uiw/react-codemirror"
import { useTranslations } from "next-intl"
import { useTheme } from "next-themes"

import { citationHighlighting } from "@/features/thesis-editor/components/extensions/citation-highlighting"
import type { EditorCommands } from "@/features/thesis-editor/hooks/thesis/use-editor-commands"
import { useEditorCommands } from "@/features/thesis-editor/hooks/thesis/use-editor-commands"

import type { ReactCodeMirrorRef } from "@uiw/react-codemirror"

export interface CodeMirrorEditorProps {
  content: string
  onChange: (value: string) => void
  onSave: () => void
  className?: string
  isLoading?: boolean
}

export type CodeMirrorEditorRef = EditorCommands

// The GitHub dark highlight style paints markdown prose markers — headings,
// **bold** and *italic* — in purple (#d2a8ff), which reads like syntax noise
// rather than formatted text. Recolour just those tags to the editor's normal
// text colour (keeping their weight/slant); code-block tokens (keywords,
// strings, comments…) keep GitHub's original colours. We pull the tag objects
// straight out of githubDarkStyle because @lezer/highlight's `tags` can't be
// imported under pnpm's strict node_modules. githubDarkInit appends our
// overrides after the defaults, so they win.
// githubDarkStyle ships effectively untyped; recover the real TagStyle element
// type from githubDarkInit's own `styles` parameter so the overrides we build
// stay assignable to it (its `tag` is @lezer/highlight's Tag, which we can't
// import directly under pnpm's strict node_modules).
type TagStyleEntry = NonNullable<
  NonNullable<Parameters<typeof githubDarkInit>[0]>["styles"]
>[number]
type LezerTag = Exclude<TagStyleEntry["tag"], readonly unknown[]>

const githubDarkTags: LezerTag[] = (githubDarkStyle as readonly TagStyleEntry[]).flatMap(
  // concat flattens a single tag or a tag array uniformly, sidestepping
  // Array.isArray (which narrows the readonly tag tuple to any[]).
  (style) => ([] as LezerTag[]).concat(style.tag)
)

const findTag = (name: string): LezerTag | undefined =>
  githubDarkTags.find((tag) => String(tag) === name)

const proseStyleOverrides = (
  [
    { name: "heading", fontWeight: "bold" },
    { name: "strong", fontWeight: "bold" },
    { name: "emphasis", fontStyle: "italic" },
  ] as const
).flatMap(({ name, ...style }) => {
  const tag = findTag(name)
  return tag != null ? [{ tag, color: defaultSettingsGithubDark.foreground, ...style }] : []
})

const githubDarkNoPurpleHeadings = githubDarkInit({
  settings: {
    // GitHub's hard-coded near-black (#0d1117) read darker than the rest of the
    // dark UI. Mirror the light theme instead: there the writing surface is pure
    // white (card) sitting a step above the off-white panel (background). So pin
    // the editor to --card (one step lighter than the panel's --background),
    // giving the same subtle "lifted paper" separation in dark mode.
    background: "hsl(var(--card))",
    gutterBackground: "hsl(var(--card))",
    // GitHub's navy selection (#003d73) clashes with the sage palette; use a
    // translucent brand green that stays legible over the inherited background.
    selection: "hsla(150, 30%, 45%, 0.30)",
    selectionMatch: "hsla(150, 30%, 45%, 0.30)",
  },
  styles: proseStyleOverrides,
})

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

    const theme = resolvedTheme === "dark" ? githubDarkNoPurpleHeadings : githubLight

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
