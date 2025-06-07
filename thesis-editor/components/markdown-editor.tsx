"use client"

import { useCallback, useEffect, useMemo, useRef } from "react"

import { AnimatePresence, motion } from "framer-motion"

import { AiChat } from "@/components/ai-chat"
import { AiOptimizeView } from "@/components/ai-optimize-view"
import { DocxPreview } from "@/components/docx-preview"
import { ImageManagement } from "@/components/image-management"
import { LineNumbers } from "@/components/line-numbers"
import { MarkdownPreview } from "@/components/markdown-preview"
import { MarkdownToolbar } from "@/components/markdown-toolbar"
import { MetadataEditor } from "@/components/metadata-editor"
import { ResizablePanel } from "@/components/resizable"
import { Textarea } from "@/components/ui/textarea"
import { useEditorHistory } from "@/hooks/use-editor-history"
import { useThesisEditor } from "@/hooks/use-thesis-editor"
import { useToast } from "@/hooks/use-toast"
import { useImageStore } from "@/store/image-store"

// Import our custom hooks and components
import { EditorToolbar } from "./markdown-editor/components"
import {
  useEditorState,
  useFileOperations,
  useKeyboardShortcuts,
  useMarkdownOperations,
} from "./markdown-editor/hooks"

export function MarkdownEditor({ thesisId }: { thesisId?: string }) {
  // Use the new thesis editor hook
  const thesisEditorHook = useThesisEditor({
    thesisId,
  })
  const { thesis, hasUnsavedChanges, isLoading, error, handleSave, setContent } = thesisEditorHook
  const { images, addImage, updateImage } = useImageStore()
  const { toast } = useToast()

  // Handle error display
  useEffect(() => {
    if (error) {
      console.error("Failed to load thesis:", error)
      toast({
        title: "Error loading thesis",
        description: "Failed to load the thesis data.",
        variant: "destructive",
      })
    }
  }, [error, toast])

  // Use editor history for undo/redo - handle null thesis case
  const { content, updateContent, undo, redo, canUndo, canRedo } = useEditorHistory(
    thesis?.content || ""
  )

  // Sync content with thesis store
  useEffect(() => {
    setContent(content)
  }, [content, setContent])

  // Refs
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const editorContainerRef = useRef<HTMLDivElement>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)

  // Custom hooks
  const {
    editorMode,
    activeTab,
    isAiOptimizeMode,
    handleModeChange,
    handleTabChange,
    toggleAiOptimizeMode,
  } = useEditorState()

  const { insertMarkdown, handleImageInsert } = useMarkdownOperations({
    content,
    textareaRef,
    updateContent,
  })

  const { handleImport, handleFileImport } = useFileOperations({
    fileInputRef,
    updateContent,
  })

  // Handle manual save
  const handleManualSave = useCallback(async () => {
    await handleSave()
  }, [handleSave])

  // Setup keyboard shortcuts
  useKeyboardShortcuts({
    editorMode,
    textareaRef,
    insertMarkdown,
    handleManualSave,
    undo,
    redo,
  })

  // Add a function to handle applying AI optimizations
  const handleApplyAiOptimizations = useCallback(
    (optimizedContent: string) => {
      updateContent(optimizedContent)
      toggleAiOptimizeMode()
      toast({
        title: "AI optimizations applied",
        description: "Your content has been updated with AI optimizations.",
      })
    },
    [updateContent, toggleAiOptimizeMode, toast]
  )

  // Use useMemo to optimize rendering
  const renderEditorContent = useMemo(() => {
    if (isAiOptimizeMode) {
      return (
        <AiOptimizeView
          originalContent={content}
          onCancel={toggleAiOptimizeMode}
          onComplete={handleApplyAiOptimizations}
        />
      )
    } else if (editorMode === "edit") {
      return (
        <>
          {/* Markdown Toolbar */}
          <MarkdownToolbar
            simplified
            canRedo={canRedo}
            canUndo={canUndo}
            images={images}
            onAddImage={image => addImage(image.src, image.alt, image.type)}
            onFormatAction={insertMarkdown}
            onImageInsert={handleImageInsert}
            onRedo={redo}
            onUndo={undo}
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
              onChange={e => updateContent(e.target.value)}
            />
          </div>
        </>
      )
    } else if (editorMode === "metadata") {
      return <MetadataEditor thesisEditorHook={thesisEditorHook} />
    } else {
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
                  onAddImage={image => addImage(image.src, image.alt, image.type)}
                  onInsertImage={handleImageInsert}
                  onUpdateImage={updateImage}
                />
              </div>
            </div>
          </div>
        </div>
      )
    }
  }, [
    editorMode,
    content,
    undo,
    redo,
    canUndo,
    canRedo,
    images,
    addImage,
    updateImage,
    isAiOptimizeMode,
    handleApplyAiOptimizations,
    handleImageInsert,
    insertMarkdown,
    toggleAiOptimizeMode,
    updateContent,
  ])

  // Use useMemo to optimize rendering
  const renderPreviewContent = useMemo(() => {
    // Don't render preview if thesis is null
    if (!thesis) {
      return (
        <div className="flex h-full items-center justify-center text-muted-foreground">
          <p>No thesis loaded</p>
        </div>
      )
    }

    switch (activeTab) {
      case "markdown":
        return (
          <div className="h-full overflow-auto">
            <MarkdownPreview thesis={{ ...thesis, content }} />
          </div>
        )
      case "docx":
        return (
          <div className="h-full overflow-auto">
            <DocxPreview thesis={{ ...thesis, content }} />
          </div>
        )
      case "chat":
        return (
          <div className="h-full overflow-hidden">
            <AiChat thesis={{ ...thesis, content }} onOptimizeClick={toggleAiOptimizeMode} />
          </div>
        )
      default:
        return null
    }
  }, [activeTab, thesis, content, toggleAiOptimizeMode])

  return (
    <>
      {/* Hidden file input for import */}
      <input
        ref={fileInputRef}
        accept=".md,.markdown,.txt"
        className="hidden"
        type="file"
        onChange={handleFileImport}
      />

      {/* Main toolbar */}
      <EditorToolbar
        editorMode={editorMode}
        hasUnsavedChanges={hasUnsavedChanges}
        onImport={handleImport}
        onModeChange={handleModeChange}
        onSave={handleManualSave}
        title={thesisId ? thesis?.title || "Untitled Document" : undefined}
        showBackButton={!!thesisId}
        backHref={thesisId ? "/" : undefined}
        activeTab={activeTab}
        onTabChange={handleTabChange}
      />

      {/* Main content area with resizable panels */}
      <ResizablePanel className="relative flex-1 overflow-hidden">
        {/* Editor section */}
        <div className="flex h-full flex-col overflow-hidden">
          <AnimatePresence mode="wait">
            <motion.div
              key={editorMode + (isAiOptimizeMode ? "-ai" : "")}
              animate={{ opacity: 1, y: 0 }}
              className="flex flex-1 flex-col overflow-hidden"
              exit={{ opacity: 0, y: -10 }}
              initial={{ opacity: 0, y: 10 }}
              transition={{ duration: 0.3 }}
            >
              {renderEditorContent}
            </motion.div>
          </AnimatePresence>
        </div>

        {/* Preview section */}
        <div className="h-full overflow-hidden">
          <AnimatePresence mode="wait">
            <motion.div
              key={activeTab}
              animate={{ opacity: 1, x: 0 }}
              className="h-full"
              exit={{ opacity: 0, x: -10 }}
              initial={{ opacity: 0, x: 10 }}
              transition={{ duration: 0.3 }}
            >
              {renderPreviewContent}
            </motion.div>
          </AnimatePresence>
        </div>
      </ResizablePanel>
    </>
  )
}
