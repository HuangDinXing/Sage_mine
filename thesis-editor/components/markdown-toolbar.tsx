"use client"

import {
  Bold,
  Heading1,
  Heading2,
  Heading3,
  ImageIcon,
  Italic,
  Link,
  List,
  ListOrdered,
  Quote,
  Redo2,
  Undo2,
} from "lucide-react"

import type { ManagedImage } from "@/components/image-management"
import { ImageManagement } from "@/components/image-management"
import { LatexEditor } from "@/components/latex-editor"
import { TableEditor } from "@/components/table-editor"
import { Button } from "@/components/ui/button"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"
import { APP_CONFIG } from "@/config/app-config"

interface MarkdownToolbarProps {
  onFormatAction: (prefix: string, suffix?: string) => void
  onImageInsert: (markdownText: string) => void
  onUndo: () => void
  onRedo: () => void
  canUndo: boolean
  canRedo: boolean
  images: ManagedImage[]
  onAddImage: (image: ManagedImage) => void
  simplified?: boolean
}

export function MarkdownToolbar({
  onFormatAction,
  onImageInsert,
  onUndo,
  onRedo,
  canUndo,
  canRedo,
  images,
  onAddImage,
  simplified = false,
}: MarkdownToolbarProps) {
  // Define the essential formatting actions
  const essentialFormatActions = [
    {
      icon: <Heading1 className="h-4 w-4" />,
      label: "Heading 1",
      action: () => onFormatAction("# "),
    },
    {
      icon: <Heading2 className="h-4 w-4" />,
      label: "Heading 2",
      action: () => onFormatAction("## "),
    },
    {
      icon: <Heading3 className="h-4 w-4" />,
      label: "Heading 3",
      action: () => onFormatAction("### "),
    },
    { icon: <Bold className="h-4 w-4" />, label: "Bold", action: () => onFormatAction("**", "**") },
    {
      icon: <Italic className="h-4 w-4" />,
      label: "Italic",
      action: () => onFormatAction("_", "_"),
    },
    {
      icon: <List className="h-4 w-4" />,
      label: "Bullet List",
      action: () => onFormatAction("- "),
    },
    {
      icon: <ListOrdered className="h-4 w-4" />,
      label: "Numbered List",
      action: () => onFormatAction("1. "),
    },
    {
      icon: <Link className="h-4 w-4" />,
      label: "Link",
      action: () => onFormatAction("[", "](url)"),
    },
    {
      icon: <Quote className="h-4 w-4" />,
      label: "Blockquote",
      action: () => onFormatAction("> "),
    },
    {
      icon: <ImageIcon className="h-4 w-4" />,
      label: "Image",
      action: () => onFormatAction("![alt text](", ")"),
    },
  ]

  // Handle LaTeX insertion
  const handleLatexInsert = (latexCode: string, isInline: boolean) => {
    if (isInline) {
      onFormatAction(`$${latexCode}$`)
    } else {
      onFormatAction(`\n$$\n${latexCode}\n$$\n`)
    }
  }

  // Handle table insertion
  const handleTableInsert = (tableMarkdown: string) => {
    onFormatAction(`\n${tableMarkdown}\n`)
  }

  return (
    <div className="flex flex-wrap items-center gap-1 border-b bg-muted/30 p-2">
      <TooltipProvider>
        <Tooltip>
          <TooltipTrigger asChild>
            <Button
              className="h-8 w-8 p-0"
              disabled={!canUndo}
              size="sm"
              variant="ghost"
              onClick={onUndo}
            >
              <Undo2 className="h-4 w-4" />
              <span className="sr-only">Undo</span>
            </Button>
          </TooltipTrigger>
          <TooltipContent>
            <p>Undo (Ctrl+Z)</p>
          </TooltipContent>
        </Tooltip>
      </TooltipProvider>

      <TooltipProvider>
        <Tooltip>
          <TooltipTrigger asChild>
            <Button
              className="mr-1 h-8 w-8 p-0"
              disabled={!canRedo}
              size="sm"
              variant="ghost"
              onClick={onRedo}
            >
              <Redo2 className="h-4 w-4" />
              <span className="sr-only">Redo</span>
            </Button>
          </TooltipTrigger>
          <TooltipContent>
            <p>Redo (Ctrl+Y)</p>
          </TooltipContent>
        </Tooltip>
      </TooltipProvider>

      <div className="mx-1 h-6 border-l" />

      {essentialFormatActions.map(action => (
        <TooltipProvider key={`${action.label}-${action.icon.type ?? "icon"}`}>
          <Tooltip>
            <TooltipTrigger asChild>
              <Button className="h-8 w-8 p-0" size="sm" variant="ghost" onClick={action.action}>
                {action.icon}
                <span className="sr-only">{action.label}</span>
              </Button>
            </TooltipTrigger>
            <TooltipContent>
              <p>{action.label}</p>
            </TooltipContent>
          </Tooltip>
        </TooltipProvider>
      ))}

      {APP_CONFIG.features.latex ? <LatexEditor onInsert={handleLatexInsert} /> : null}

      {APP_CONFIG.features.tableEditor ? <TableEditor onInsert={handleTableInsert} /> : null}

      {!simplified && (
        <>
          <div className="mx-1 h-6 border-l" />
          <ImageManagement images={images} onAddImage={onAddImage} onInsertImage={onImageInsert} />
        </>
      )}
    </div>
  )
}
