"use client"

import {
  BookOpen,
  Edit,
  Eye,
  FileOutput,
  FileText,
  GraduationCap,
  ImageIcon,
  MessageSquare,
  Save,
  Settings,
  Tag,
  Users,
} from "lucide-react"

import { AuthButton } from "@/components/auth/auth-button"
import { ThemeToggle } from "@/components/theme/theme-toggle"
import { useThesisDataContext } from "@/components/thesis-editor/providers"
import type { LeftSideTab, RightSideTab } from "@/components/thesis-editor/types"
import { ActionButton } from "@/components/ui/action-button"
import { Badge } from "@/components/ui/badge"
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { useEditorStore, useValidationStore } from "@/store"

interface TabConfig<T extends string> {
  value: T
  icon: React.ElementType
  label: string
  showLabel?: boolean
  errorTypes?: string[]
}

const leftTabs: TabConfig<LeftSideTab>[] = [
  { value: "editor", icon: Edit, label: "Content", showLabel: true },
  {
    value: "thesis-info",
    icon: FileText,
    label: "Overview",
    showLabel: true,
    errorTypes: ["title"],
  },
  { value: "metadata", icon: GraduationCap, label: "Metadata", showLabel: true },
  { value: "authors", icon: Users, label: "Authors", errorTypes: ["authors"] },
  { value: "keywords", icon: Tag, label: "Keywords", errorTypes: ["keywords"] },
  { value: "references", icon: BookOpen, label: "References", errorTypes: ["references"] },
  { value: "settings", icon: Settings, label: "Settings" },
  { value: "images", icon: ImageIcon, label: "Images" },
]

const rightTabs: TabConfig<RightSideTab>[] = [
  { value: "preview", icon: Eye, label: "Preview", showLabel: true },
  { value: "docx", icon: FileOutput, label: "File", showLabel: true },
  { value: "chat", icon: MessageSquare, label: "Chat", showLabel: true },
]

export function MainToolbar() {
  const { hasUnsavedChanges, handleSave, isLoading } = useThesisDataContext()
  const {
    handleLeftSideChange: handleModeChange,
    leftSideTab: editorMode,
    rightSideTab: activeTab,
    handleRightSideChange: handleTabChange,
  } = useEditorStore()
  const { errors } = useValidationStore()

  return (
    <div className="flex w-full items-center gap-2 border-b p-2 backdrop-blur">
      {/* Left Side tabs */}
      <Tabs
        className="mr-2"
        defaultValue="editor"
        value={editorMode}
        onValueChange={value => {
          handleModeChange(value as LeftSideTab)
        }}
      >
        <TabsList>
          {leftTabs.map(({ value, icon: Icon, label, showLabel, errorTypes }) => {
            const tabErrorCount = errorTypes
              ? errors.filter(e => errorTypes.includes(e.type)).length
              : 0
            const hasTabErrors = tabErrorCount > 0

            return (
              <TabsTrigger key={value} value={value}>
                <Tooltip>
                  <TooltipTrigger asChild>
                    <span className="flex items-center gap-1.5">
                      <Icon className={`h-4 w-4 ${hasTabErrors ? "text-red-500" : ""}`} />
                      {hasTabErrors ? (
                        <Badge
                          className="flex h-4 w-4 items-center justify-center rounded-full p-0 text-[10px]"
                          variant="destructive"
                        >
                          {tabErrorCount}
                        </Badge>
                      ) : null}
                      {showLabel && <span className="text-xs">{label}</span>}
                    </span>
                  </TooltipTrigger>
                  <TooltipContent side="bottom">
                    <p>{label}</p>
                  </TooltipContent>
                </Tooltip>
              </TabsTrigger>
            )
          })}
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
          {rightTabs.map(({ value, icon: Icon, label, showLabel }) => (
            <TabsTrigger key={value} value={value}>
              <Tooltip>
                <TooltipTrigger asChild>
                  <span className="flex items-center gap-1.5">
                    <Icon className="h-4 w-4" />
                    {showLabel && <span className="text-xs">{label}</span>}
                  </span>
                </TooltipTrigger>
                <TooltipContent side="bottom">
                  <p>{label}</p>
                </TooltipContent>
              </Tooltip>
            </TabsTrigger>
          ))}
        </TabsList>
      </Tabs>
    </div>
  )
}
