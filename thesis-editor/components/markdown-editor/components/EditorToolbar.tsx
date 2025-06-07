"use client"

import React from "react"

import { ArrowLeft, Edit, ImageIcon, Save, Settings, Upload } from "lucide-react"
import Link from "next/link"

import { AuthButton } from "@/components/auth/auth-button"
import { KeyboardShortcutsHelp } from "@/components/keyboard-shortcuts-help"
import { ThemeToggle } from "@/components/theme-toggle"
import { Button } from "@/components/ui/button"
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"
import type { EditorMode, PreviewTab } from "@/config/app-config"
import { APP_CONFIG } from "@/config/app-config"

import { PreviewTabs } from "./PreviewTabs"

interface EditorToolbarProps {
  editorMode: EditorMode
  hasUnsavedChanges: boolean
  onModeChange: (mode: EditorMode) => void
  onSave: () => void
  onImport: () => void
  // Navigation props
  title?: string
  showBackButton?: boolean
  backHref?: string
  onBack?: () => void
  // Preview tabs props
  activeTab?: PreviewTab
  onTabChange?: (tab: PreviewTab) => void
}

export const EditorToolbar = React.memo<EditorToolbarProps>(
  ({
    editorMode,
    hasUnsavedChanges,
    onModeChange,
    onSave,
    onImport,
    title,
    showBackButton,
    backHref,
    onBack,
    activeTab,
    onTabChange,
  }) => (
    <div className="relative flex w-full items-center gap-2 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60 p-2">
      {/* Navigation section */}
      {showBackButton && (
        <>
          {backHref ? (
            <Link href={backHref}>
              <Button variant="ghost" size="sm" className="gap-2">
                <ArrowLeft className="h-4 w-4" />
                Back to List
              </Button>
            </Link>
          ) : onBack ? (
            <Button variant="ghost" size="sm" className="gap-2" onClick={onBack}>
              <ArrowLeft className="h-4 w-4" />
              Back to List
            </Button>
          ) : null}
        </>
      )}

      {/* Editor controls */}
      <Tabs
        className="mr-2"
        value={editorMode}
        onValueChange={value => {
          if (value === "edit" || value === "metadata" || value === "images") {
            onModeChange(value as EditorMode)
          }
        }}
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
            <Button className="relative" size="icon" variant="ghost" onClick={onSave}>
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
            <Button size="icon" variant="ghost" onClick={onImport}>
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

      {/* Right side controls */}
      <div className="ml-auto flex items-center gap-1">
        <AuthButton />

        {APP_CONFIG.features.darkMode ? <ThemeToggle /> : null}

        {activeTab && onTabChange && (
          <PreviewTabs activeTab={activeTab} onTabChange={onTabChange} />
        )}
      </div>
    </div>
  )
)

EditorToolbar.displayName = "EditorToolbar"
