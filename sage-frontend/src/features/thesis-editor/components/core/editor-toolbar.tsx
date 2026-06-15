"use client"

import {
  Bold,
  BookOpen,
  ActivityIcon as Function,
  Heading1,
  Heading2,
  Heading3,
  Italic,
  List,
  ListOrdered,
  Table,
} from "lucide-react"
import { memo } from "react"

import { useTranslations } from "next-intl"

import { ActionButton } from "@/components/shared/action-button"
import type { CodeMirrorEditorRef } from "@/features/thesis-editor/components/core/code-mirror-editor"
import { CitationPicker } from "@/features/thesis-editor/components/tools/citation-picker"
import { KeyboardShortcutsHelp } from "@/features/thesis-editor/components/tools/keyboard-shortcuts-help"
import { LatexEditor } from "@/features/thesis-editor/components/tools/latex-editor"
import { TableEditor } from "@/features/thesis-editor/components/tools/table-editor"
import type { InsertOptions } from "@/features/thesis-editor/hooks/thesis/use-editor-commands"
import type { Reference } from "@/types"

interface ToolbarAction {
  icon: React.ComponentType<{ className?: string }>
  labelKey: string
  content: string
  options?: InsertOptions
}

// labelKey is resolved with t() inside the component (thesisEditor.tools namespace)
const TOOLBAR_ACTIONS: readonly ToolbarAction[] = [
  { icon: Heading1, labelKey: "heading1", content: "# " },
  { icon: Heading2, labelKey: "heading2", content: "## " },
  { icon: Heading3, labelKey: "heading3", content: "### " },
  { icon: Bold, labelKey: "bold", content: "**{}**", options: { wrapSelection: true } },
  { icon: Italic, labelKey: "italic", content: "_{}_", options: { wrapSelection: true } },
  { icon: List, labelKey: "bulletList", content: "- " },
  { icon: ListOrdered, labelKey: "numberedList", content: "1. " },
] as const

interface EditorToolbarProps {
  editorRef: React.RefObject<CodeMirrorEditorRef | null>
  references: Reference[]
}

// Memoized so it stays put while the user types: its props (a stable editorRef
// and the preserved references array) don't change per keystroke, even though
// its parent re-renders to feed the new content to CodeMirror.
const EditorToolbarBase = ({ editorRef, references }: EditorToolbarProps) => {
  const t = useTranslations("thesisEditor.tools")

  return (
    <div className="flex items-center justify-between border-b bg-background px-3 py-2">
      <div className="flex flex-wrap items-center gap-2">
        {TOOLBAR_ACTIONS.map(({ icon: Icon, labelKey, content, options }) => (
          <ActionButton
            key={labelKey}
            icon={<Icon className="h-4 w-4" />}
            label={t(labelKey)}
            onClick={() => editorRef.current?.insertContent(content, options)}
          />
        ))}

        <LatexEditor
          trigger={
            <ActionButton icon={<Function className="h-4 w-4" />} label={t("insertLatex")} />
          }
          onInsert={(latexCode, isInline) => {
            const content = isInline ? `$${latexCode}$` : `\n$$\n${latexCode}\n$$\n`
            editorRef.current?.insertContent(content)
          }}
        />

        <TableEditor
          trigger={<ActionButton icon={<Table className="h-4 w-4" />} label={t("insertTable")} />}
          onInsert={(tableMarkdown) => editorRef.current?.insertContent(`\n${tableMarkdown}\n`)}
        />

        <CitationPicker
          references={references}
          trigger={
            <ActionButton icon={<BookOpen className="h-4 w-4" />} label={t("insertCitation")} />
          }
          onSelect={(citeKey) => editorRef.current?.insertContent(`[@${citeKey}]`)}
        />

        <KeyboardShortcutsHelp />

        {/* TODO: image feature */}
        {/* {onAddImage && onImageInsert && (
            <ImageManagement
              trigger={<EditorAction icon={<Image className="h-4 w-4" />} label="Insert Image" />}
              images={images || []}
              onAddImage={onAddImage}
              onInsertImage={onImageInsert}
            />
          )} */}
      </div>
    </div>
  )
}

export const EditorToolbar = memo(EditorToolbarBase)
