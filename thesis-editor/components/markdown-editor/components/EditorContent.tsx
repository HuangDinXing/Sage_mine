"use client"

import React from "react"

import { AiOptimizeView } from "@/components/ai-optimize-view"
import { ImageManagement } from "@/components/image-management"
import { LineNumbers } from "@/components/line-numbers"
import { MarkdownToolbar } from "@/components/markdown-toolbar"
import { MetadataEditor } from "@/components/metadata-editor"
import { Textarea } from "@/components/ui/textarea"
import type { EditorMode } from "@/config/app-config"
import { useThesisEditor } from "@/hooks/use-thesis-editor"
import type { Image } from "@/types"

interface EditorContentProps {
  editorMode: EditorMode
  isAiOptimizeMode: boolean
  thesisEditorHook: ReturnType<typeof useThesisEditor>
  content: string
  canUndo: boolean
  canRedo: boolean
  images: Image[]
  textareaRef: React.RefObject<HTMLTextAreaElement>
  editorContainerRef: React.RefObject<HTMLDivElement>
  onContentChange: (content: string) => void
  onUndo: () => void
  onRedo: () => void
  onAddImage: (image: { src: string; alt: string; type: Image["type"] }) => void
  onUpdateImage: (id: string, updates: Partial<Image>) => void
  onFormatAction: (prefix: string, suffix?: string) => void
  onImageInsert: (markdownText: string) => void
  onAiOptimizeCancel: () => void
  onAiOptimizeComplete: (content: string) => void
}

export const EditorContent = React.memo<EditorContentProps>(
  ({
    editorMode,
    isAiOptimizeMode,
    thesisEditorHook,
    content,
    canUndo,
    canRedo,
    images,
    textareaRef,
    editorContainerRef,
    onContentChange,
    onUndo,
    onRedo,
    onAddImage,
    onUpdateImage,
    onFormatAction,
    onImageInsert,
    onAiOptimizeCancel,
    onAiOptimizeComplete,
  }) => {
    if (isAiOptimizeMode) {
      return (
        <AiOptimizeView
          originalContent={content}
          onCancel={onAiOptimizeCancel}
          onComplete={onAiOptimizeComplete}
        />
      )
    }

    if (editorMode === "edit") {
      return (
        <>
          {/* Markdown Toolbar */}
          <MarkdownToolbar
            simplified
            canRedo={canRedo}
            canUndo={canUndo}
            images={images}
            onAddImage={onAddImage}
            onFormatAction={onFormatAction}
            onImageInsert={onImageInsert}
            onRedo={onRedo}
            onUndo={onUndo}
          />

          {/* Editor with line numbers */}
          <div ref={editorContainerRef} className="flex flex-1 overflow-hidden">
            <div className="bg-muted/20 py-4 pl-4">
              <LineNumbers className="h-full" content={content} editorRef={textareaRef} />
            </div>
            <Textarea
              ref={textareaRef}
              className="h-full flex-1 resize-none overflow-auto rounded-none border-0 p-4 font-mono leading-[21px] focus-visible:ring-0 focus-visible:ring-offset-0"
              placeholder="Type your markdown here..."
              value={content}
              onChange={e => onContentChange(e.target.value)}
            />
          </div>
        </>
      )
    }

    if (editorMode === "metadata") {
      return <MetadataEditor thesisEditorHook={thesisEditorHook} />
    }

    // Image Management Mode
    return (
      <div className="h-full flex-1 overflow-auto p-4">
        <div className="mx-auto max-w-4xl">
          <h2 className="mb-4 text-xl font-bold">Image Management</h2>
          <div className="mb-4">
            <p className="mb-4 text-sm text-muted-foreground">
              Manage all images used in your document. You can add new images, generate AI images,
              and insert them into your document.
            </p>
            <div className="flex flex-col space-y-4">
              <ImageManagement
                fullPage
                images={images}
                onAddImage={onAddImage}
                onInsertImage={onImageInsert}
                onUpdateImage={onUpdateImage}
              />
            </div>
          </div>
        </div>
      </div>
    )
  }
)

EditorContent.displayName = "EditorContent"
