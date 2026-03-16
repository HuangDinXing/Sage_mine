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

import { KeyboardShortcutsHelp } from "@/components/help/keyboard-shortcuts-help"
import type { CodeMirrorEditorRef } from "@/components/thesis-editor/core/code-mirror-editor"
import { useThesisDataContext } from "@/components/thesis-editor/providers"
import { CitationPicker } from "@/components/thesis-editor/tools/citation-picker"
import { LatexEditor } from "@/components/thesis-editor/tools/latex-editor"
import { TableEditor } from "@/components/thesis-editor/tools/table-editor"
import { ActionButton } from "@/components/ui/action-button"
import type { InsertOptions } from "@/hooks/use-editor-commands"

interface ToolbarAction {
  icon: React.ComponentType<{ className?: string }>
  label: string
  content: string
  options?: InsertOptions
}

const TOOLBAR_ACTIONS: readonly ToolbarAction[] = [
  { icon: Heading1, label: "Heading 1", content: "# " },
  { icon: Heading2, label: "Heading 2", content: "## " },
  { icon: Heading3, label: "Heading 3", content: "### " },
  { icon: Bold, label: "Bold", content: "**{}**", options: { wrapSelection: true } },
  { icon: Italic, label: "Italic", content: "_{}_", options: { wrapSelection: true } },
  { icon: List, label: "Bullet List", content: "- " },
  { icon: ListOrdered, label: "Numbered List", content: "1. " },
] as const

interface EditorToolbarProps {
  editorRef: React.RefObject<CodeMirrorEditorRef | null>
}

export const EditorToolbar = ({ editorRef }: EditorToolbarProps) => {
  const { thesis } = useThesisDataContext()
  const references = thesis?.references ?? []

  return (
    <div className="flex items-center justify-between border-b bg-background px-3 py-2">
      <div className="flex flex-wrap items-center gap-2">
        {TOOLBAR_ACTIONS.map(({ icon: Icon, label, content, options }) => (
          <ActionButton
            key={label}
            icon={<Icon className="h-4 w-4" />}
            label={label}
            onClick={() => editorRef.current?.insertContent(content, options)}
          />
        ))}

        <LatexEditor
          trigger={<ActionButton icon={<Function className="h-4 w-4" />} label="Insert LaTeX" />}
          onInsert={(latexCode, isInline) => {
            const content = isInline ? `$${latexCode}$` : `\n$$\n${latexCode}\n$$\n`
            editorRef.current?.insertContent(content)
          }}
        />

        <TableEditor
          trigger={<ActionButton icon={<Table className="h-4 w-4" />} label="Insert Table" />}
          onInsert={tableMarkdown => editorRef.current?.insertContent(`\n${tableMarkdown}\n`)}
        />

        <CitationPicker
          references={references}
          trigger={
            <ActionButton icon={<BookOpen className="h-4 w-4" />} label="Insert Citation" />
          }
          onSelect={citeKey => editorRef.current?.insertContent(`[@${citeKey}]`)}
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
