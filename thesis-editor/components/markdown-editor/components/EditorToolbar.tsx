"use client"

import React from "react"

import { Edit, ImageIcon, Save, Settings, Upload } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"
import type { EditorMode } from "@/config/app-config"

interface EditorToolbarProps {
  editorMode: EditorMode
  hasUnsavedChanges: boolean
  onModeChange: (mode: EditorMode) => void
  onSave: () => void
  onImport: () => void
}

export const EditorToolbar = React.memo<EditorToolbarProps>(
  ({ editorMode, hasUnsavedChanges, onModeChange, onSave, onImport }) => (
    <>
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
    </>
  )
)

EditorToolbar.displayName = "EditorToolbar"
