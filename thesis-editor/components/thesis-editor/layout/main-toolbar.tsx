"use client"

import { Edit, FileText, ImageIcon, MessageSquare, Save, Settings, Sparkles } from "lucide-react"

import { AuthButton } from "@/components/auth/auth-button"
import { ThemeToggle } from "@/components/theme/theme-toggle"
import { useThesisDataContext } from "@/components/thesis-editor/providers"
import { ActionButton } from "@/components/ui/action-button"
import { Badge } from "@/components/ui/badge"
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs"
import type { LeftSideTab, RightSideTab } from "@/config/app-config"
import { useEditorStore, useValidationStore } from "@/store"

export function MainToolbar() {
  const { hasUnsavedChanges, handleSave, isLoading } = useThesisDataContext()
  const {
    handleLeftSideChange: handleModeChange,
    leftSideTab: editorMode,
    rightSideTab: activeTab,
    handleRightSideChange: handleTabChange,
  } = useEditorStore()
  const { hasErrors, errors } = useValidationStore()

  return (
    <div className="flex w-full items-center gap-2 border-b p-2 backdrop-blur">
      {/* Left Side tabs */}
      <Tabs
        className="mr-2"
        defaultValue="edit"
        value={editorMode}
        onValueChange={value => {
          handleModeChange(value as LeftSideTab)
        }}
      >
        <TabsList>
          <TabsTrigger key="editor" value="editor">
            <Edit className="mr-2 h-4 w-4" />
            Editor
          </TabsTrigger>
          <TabsTrigger key="metadata" value="metadata">
            <Settings className={`mr-2 h-4 w-4 ${hasErrors ? "text-red-500" : ""}`} />

            <span className={hasErrors ? "text-red-500" : ""}>Metadata</span>
            {hasErrors ? (
              <Badge
                className="ml-2 flex h-5 w-5 items-center justify-center rounded-full p-0 text-xs"
                variant="destructive"
              >
                {errors.length}
              </Badge>
            ) : null}
          </TabsTrigger>
          <TabsTrigger key="images" value="images">
            <ImageIcon className="mr-2 h-4 w-4" />
            Images
          </TabsTrigger>
        </TabsList>
      </Tabs>

      {/* Save button */}
      <ActionButton
        disabled={isLoading}
        icon={<Save className="h-4 w-4" />}
        indicator={Boolean(hasUnsavedChanges && !isLoading)}
        isLoading={isLoading}
        label="Save"
        onClick={async () => await handleSave()}
      />

      {/* Optimize button */}
      <ActionButton
        icon={<Sparkles className="h-4 w-4" />}
        isLoading={isLoading}
        label="Optimize with AI"
        onClick={() => handleModeChange("optimize")}
      />

      <div className="ml-auto flex items-center gap-2">
        <ThemeToggle />

        <AuthButton />
      </div>

      {/* Right side tabs */}
      <Tabs
        className="w-auto"
        value={activeTab}
        onValueChange={value => {
          handleTabChange(value as RightSideTab)
        }}
      >
        <TabsList>
          <TabsTrigger value="preview">
            <FileText className="mr-2 h-4 w-4" />
            Preview
          </TabsTrigger>
          <TabsTrigger value="docx">
            <FileText className="mr-2 h-4 w-4" />
            File
          </TabsTrigger>
          <TabsTrigger value="chat">
            <MessageSquare className="mr-2 h-4 w-4" />
            Chat
          </TabsTrigger>
        </TabsList>
      </Tabs>
    </div>
  )
}
