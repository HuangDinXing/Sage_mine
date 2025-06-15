"use client"

import {
  Bold,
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
import { LatexEditor } from "@/components/thesis-editor/tools/latex-editor"
import { TableEditor } from "@/components/thesis-editor/tools/table-editor"
import { Button } from "@/components/ui/button"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"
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
  editorRef: CodeMirrorEditorRef | null
}

export const EditorToolbar = ({ editorRef }: EditorToolbarProps) => (
    <div className="flex items-center justify-between border-b bg-background px-3 py-2">
      <div className="flex flex-wrap items-center gap-2">
        {TOOLBAR_ACTIONS.map(({ icon: Icon, label, content, options }) => (
          <ToolbarButton
            key={label}
            icon={<Icon className="h-4 w-4" />}
            label={label}
            onClick={() => editorRef?.insertContent(content, options)}
          />
        ))}

        <LatexEditor
          trigger={<ToolbarButton icon={<Function className="h-4 w-4" />} label="Insert LaTeX" />}
          onInsert={(latexCode, isInline) => {
            const content = isInline ? `$${latexCode}$` : `\n$$\n${latexCode}\n$$\n`
            editorRef?.insertContent(content)
          }}
        />

        <TableEditor
          trigger={<ToolbarButton icon={<Table className="h-4 w-4" />} label="Insert Table" />}
          onInsert={tableMarkdown => editorRef?.insertContent(`\n${tableMarkdown}\n`)}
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

interface ToolbarButtonProps {
  label: string
  icon: React.ReactNode
  onClick?: () => void
  disabled?: boolean
}

const ToolbarButton = ({ label, icon, onClick, disabled }: ToolbarButtonProps) => (
    <TooltipProvider>
      <Tooltip>
        <TooltipTrigger asChild>
          <Button
            className="h-8 w-8 p-0"
            disabled={disabled}
            size="sm"
            variant="ghost"
            onClick={onClick}
          >
            {icon}
            <span className="sr-only">{label}</span>
          </Button>
        </TooltipTrigger>
        <TooltipContent>
          <p>{label}</p>
        </TooltipContent>
      </Tooltip>
    </TooltipProvider>
  )
