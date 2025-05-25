"use client"

import type React from "react"
import { useState, useRef, useMemo, useEffect } from "react"

import { motion, AnimatePresence } from "framer-motion"
import {
  FileText,
  MessageSquare,
  Save,
  Edit,
  Settings,
  ImageIcon,
  Upload,
  FileType,
} from "lucide-react"

import { AiChat } from "@/components/ai-chat"
import { AiOptimizeView } from "@/components/ai-optimize-view"
import { AuthButton } from "@/components/auth/auth-button"
import { DocxPreview } from "@/components/docx-preview"
import { ImageManagement } from "@/components/image-management"
import { KeyboardShortcutsHelp } from "@/components/keyboard-shortcuts-help"
import { LineNumbers } from "@/components/line-numbers"
import { MarkdownPreview } from "@/components/markdown-preview"
import { MarkdownToolbar } from "@/components/markdown-toolbar"
import { MetadataEditor } from "@/components/metadata-editor"
import { ResizablePanel } from "@/components/resizable"
import { ThemeToggle } from "@/components/theme-toggle"
import { Button } from "@/components/ui/button"
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Textarea } from "@/components/ui/textarea"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"
import { APP_CONFIG } from "@/config/app-config"
import type { EditorMode, PreviewTab } from "@/config/app-config"
import { useEditorHistory } from "@/hooks/use-editor-history"
import { useToast } from "@/hooks/use-toast"
import { useImageStore } from "@/store/image-store"
import { useThesisStore } from "@/store/thesis-store"

export function MarkdownEditor() {
  // Use our stores
  const { thesis, setContent, saveThesis, hasUnsavedChanges } = useThesisStore()
  const { images, addImage, updateImage } = useImageStore()
  const { toast } = useToast()

  // Use editor history for undo/redo
  const { content, updateContent, undo, redo, canUndo, canRedo } = useEditorHistory(thesis.content)

  // UI state
  const [activeTab, setActiveTab] = useState<PreviewTab>("markdown")
  const [editorMode, setEditorMode] = useState<EditorMode>("edit")
  const [isChangingMode, setIsChangingMode] = useState(false)
  const [isChangingTab, setIsChangingTab] = useState(false)
  const [isAiOptimizeMode, setIsAiOptimizeMode] = useState(false)

  // Refs
  const textareaRef = useRef<HTMLTextAreaElement>(null)
  const editorContainerRef = useRef<HTMLDivElement>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)

  // Sync content with thesis store
  useEffect(() => {
    setContent(content)
  }, [content, setContent])

  // Keyboard shortcuts
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      // Only process shortcuts when in edit mode and not in a dialog
      if (
        editorMode !== "edit" ||
        e.target instanceof HTMLInputElement ||
        e.target instanceof HTMLTextAreaElement
      ) {
        if (e.target === textareaRef.current) {
          // These shortcuts should work in the textarea

          // Save: Ctrl+S or Cmd+S
          if ((e.ctrlKey || e.metaKey) && e.key === "s") {
            e.preventDefault()
            handleManualSave()
          }

          // Undo: Ctrl+Z or Cmd+Z
          if ((e.ctrlKey || e.metaKey) && e.key === "z" && !e.shiftKey) {
            e.preventDefault()
            undo()
          }

          // Redo: Ctrl+Y or Cmd+Y or Ctrl+Shift+Z or Cmd+Shift+Z
          if ((e.ctrlKey || e.metaKey) && (e.key === "y" || (e.key === "z" && e.shiftKey))) {
            e.preventDefault()
            redo()
          }

          // Bold: Ctrl+B or Cmd+B
          if ((e.ctrlKey || e.metaKey) && e.key === "b") {
            e.preventDefault()
            insertMarkdown("**", "**")
          }

          // Italic: Ctrl+I or Cmd+I
          if ((e.ctrlKey || e.metaKey) && e.key === "i") {
            e.preventDefault()
            insertMarkdown("_", "_")
          }

          // Heading 1: Ctrl+1
          if ((e.ctrlKey || e.metaKey) && e.key === "1") {
            e.preventDefault()
            insertMarkdown("# ")
          }

          // Heading 2: Ctrl+2
          if ((e.ctrlKey || e.metaKey) && e.key === "2") {
            e.preventDefault()
            insertMarkdown("## ")
          }

          // Heading 3: Ctrl+3
          if ((e.ctrlKey || e.metaKey) && e.key === "3") {
            e.preventDefault()
            insertMarkdown("### ")
          }

          // Link: Ctrl+K
          if ((e.ctrlKey || e.metaKey) && e.key === "k") {
            e.preventDefault()
            insertMarkdown("[", "](url)")
          }

          // List: Ctrl+L
          if ((e.ctrlKey || e.metaKey) && e.key === "l" && !e.shiftKey) {
            e.preventDefault()
            insertMarkdown("- ")
          }

          // Ordered List: Ctrl+Shift+L
          if ((e.ctrlKey || e.metaKey) && e.key === "l" && e.shiftKey) {
            e.preventDefault()
            insertMarkdown("1. ")
          }

          // Blockquote: Ctrl+>
          if ((e.ctrlKey || e.metaKey) && e.key === ">") {
            e.preventDefault()
            insertMarkdown("> ")
          }

          // Code: Ctrl+`
          if ((e.ctrlKey || e.metaKey) && e.key === "`") {
            e.preventDefault()
            insertMarkdown("`", "`")
          }
        }
        return
      }

      // Global shortcuts (work anywhere)

      // Show keyboard shortcuts: Ctrl+/
      if ((e.ctrlKey || e.metaKey) && e.key === "/") {
        e.preventDefault()
        // Toggle keyboard shortcuts dialog
        document.querySelector('[aria-label="Keyboard Shortcuts"]')?.click()
      }
    }

    document.addEventListener("keydown", handleKeyDown)
    return () => {
      document.removeEventListener("keydown", handleKeyDown)
    }
  }, [undo, redo, editorMode])

  // Handle manual save
  const handleManualSave = () => {
    saveThesis()
    toast({
      title: "Document saved",
      description: "Your document has been saved successfully.",
    })
  }

  // Add mode change animation
  const handleModeChange = (mode: EditorMode) => {
    setIsChangingMode(true)
    setTimeout(() => {
      setEditorMode(mode)
      setIsChangingMode(false)
    }, 300)
  }

  // Add tab change animation
  const handleTabChange = (tab: PreviewTab) => {
    setIsChangingTab(true)
    setTimeout(() => {
      setActiveTab(tab)
      setIsChangingTab(false)
    }, 300)
  }

  // Import function
  const handleImport = () => {
    if (fileInputRef.current) {
      fileInputRef.current.click()
    }
  }

  // Handle file import
  const handleFileImport = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return

    const reader = new FileReader()
    reader.onload = event => {
      const content = event.target?.result as string
      updateContent(content)
    }
    reader.readAsText(file)

    // Reset file input
    if (fileInputRef.current) {
      fileInputRef.current.value = ""
    }
  }

  const insertMarkdown = (prefix: string, suffix = "") => {
    const textarea = textareaRef.current
    if (!textarea) return

    const start = textarea.selectionStart
    const end = textarea.selectionEnd
    const selectedText = content.substring(start, end)
    const newText =
      content.substring(0, start) + prefix + selectedText + suffix + content.substring(end)

    updateContent(newText)

    // Set cursor position after the operation
    setTimeout(() => {
      textarea.focus()
      if (selectedText) {
        // If text was selected, maintain the selection with the new formatting
        textarea.setSelectionRange(start + prefix.length, end + prefix.length)
      } else {
        // If no text was selected, place cursor after the prefix
        const newPosition = start + prefix.length
        textarea.setSelectionRange(newPosition, newPosition)
      }
    }, 0)
  }

  const handleImageInsert = (markdownText: string) => {
    const textarea = textareaRef.current
    if (!textarea) return

    const start = textarea.selectionStart
    const newText = content.substring(0, start) + markdownText + content.substring(start)

    updateContent(newText)

    // Set cursor position after the inserted image markdown
    setTimeout(() => {
      textarea.focus()
      textarea.setSelectionRange(start + markdownText.length, start + markdownText.length)
    }, 0)
  }

  // Add a function to handle applying AI optimizations
  const handleApplyAiOptimizations = (optimizedContent: string) => {
    updateContent(optimizedContent)
    setIsAiOptimizeMode(false)
    toast({
      title: "AI optimizations applied",
      description: "Your content has been updated with AI optimizations.",
    })
  }

  // Add a function to toggle AI optimization mode
  const toggleAiOptimizeMode = () => {
    setIsAiOptimizeMode(!isAiOptimizeMode)
  }

  // Use useMemo to optimize rendering
  const renderEditorContent = useMemo(() => {
    if (isAiOptimizeMode) {
      return (
        <AiOptimizeView
          originalContent={content}
          onCancel={() => setIsAiOptimizeMode(false)}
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
      return <MetadataEditor />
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
                  onInsertImage={handleImageInsert}
                  onUpdateImage={updateImage}
                  onAddImage={image => addImage(image.src, image.alt, image.type)}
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
  ])

  // Use useMemo to optimize rendering
  const renderPreviewContent = useMemo(() => {
    if (activeTab === "markdown") {
      return (
        <div className="h-full overflow-auto">
          <MarkdownPreview thesis={{ ...thesis, content }} />
        </div>
      )
    } else if (activeTab === "docx") {
      return (
        <div className="h-full overflow-auto">
          <DocxPreview thesis={{ ...thesis, content }} />
        </div>
      )
    } else if (activeTab === "chat") {
      return (
        <div className="h-full overflow-hidden">
          <AiChat thesis={{ ...thesis, content }} onOptimizeClick={toggleAiOptimizeMode} />
        </div>
      )
    }
  }, [activeTab, thesis, content])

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
      <div className="flex w-full items-center gap-2 border-b bg-background p-2">
        <Tabs
          className="mr-2"
          value={editorMode}
          onValueChange={value => handleModeChange(value as EditorMode)}
        >
          <TabsList>
            <TabsTrigger value="edit">
              <Edit className="mr-2 h-4 w-4" />
              Editor
            </TabsTrigger>
            <TabsTrigger value="metadata">
              <Settings className="mr-2 h-4 w-4" />
              Metadata
            </TabsTrigger>
            <TabsTrigger value="images">
              <ImageIcon className="mr-2 h-4 w-4" />
              Images
            </TabsTrigger>
          </TabsList>
        </Tabs>

        <TooltipProvider>
          <Tooltip>
            <TooltipTrigger asChild>
              <Button className="relative" size="icon" variant="ghost" onClick={handleManualSave}>
                <Save className="h-4 w-4" />
                {hasUnsavedChanges ? (
                  <span className="absolute right-1 top-1 h-2 w-2 rounded-full border border-background bg-primary" />
                ) : null}
                <span className="sr-only">Save</span>
              </Button>
            </TooltipTrigger>
            <TooltipContent>
              <p>Save document (Ctrl+S)</p>
            </TooltipContent>
          </Tooltip>
        </TooltipProvider>

        <TooltipProvider>
          <Tooltip>
            <TooltipTrigger asChild>
              <Button size="icon" variant="ghost" onClick={handleImport}>
                <Upload className="h-4 w-4" />
                <span className="sr-only">Import</span>
              </Button>
            </TooltipTrigger>
            <TooltipContent>
              <p>Import markdown</p>
            </TooltipContent>
          </Tooltip>
        </TooltipProvider>

        <KeyboardShortcutsHelp />

        <div className="ml-auto flex items-center gap-1">
          <AuthButton />

          {APP_CONFIG.features.darkMode ? <ThemeToggle /> : null}

          <Tabs
            className="w-auto"
            value={activeTab}
            onValueChange={value => handleTabChange(value as PreviewTab)}
          >
            <TabsList>
              <TabsTrigger value="markdown">
                <FileText className="mr-2 h-4 w-4" />
                Markdown
              </TabsTrigger>
              <TabsTrigger value="docx">
                <FileType className="mr-2 h-4 w-4" />
                DOCX
              </TabsTrigger>
              <TabsTrigger value="chat">
                <MessageSquare className="mr-2 h-4 w-4" />
                AI Chat
              </TabsTrigger>
            </TabsList>
          </Tabs>
        </div>
      </div>

      {/* Main content area with resizable panels */}
      <ResizablePanel className="flex-1 overflow-hidden">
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
