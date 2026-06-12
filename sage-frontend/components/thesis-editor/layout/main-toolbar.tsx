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
import { useTranslations } from "next-intl"

import { UserMenuButton } from "@/components/layout/user-menu-button"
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
  labelKey: string
  showLabel?: boolean
  errorTypes?: string[]
}

// labelKey is resolved with t() inside the component (thesisEditor.shared namespace)
const leftTabs: TabConfig<LeftSideTab>[] = [
  { value: "editor", icon: Edit, labelKey: "tabContent", showLabel: true },
  {
    value: "thesis-info",
    icon: FileText,
    labelKey: "tabOverview",
    showLabel: true,
    errorTypes: ["title"],
  },
  { value: "metadata", icon: GraduationCap, labelKey: "tabMetadata", showLabel: true },
  { value: "authors", icon: Users, labelKey: "tabAuthors", errorTypes: ["authors"] },
  { value: "keywords", icon: Tag, labelKey: "tabKeywords", errorTypes: ["keywords"] },
  { value: "references", icon: BookOpen, labelKey: "tabReferences", errorTypes: ["references"] },
  { value: "settings", icon: Settings, labelKey: "tabSettings" },
  { value: "images", icon: ImageIcon, labelKey: "tabImages" },
]

const rightTabs: TabConfig<RightSideTab>[] = [
  { value: "preview", icon: Eye, labelKey: "tabPreview", showLabel: true },
  { value: "docx", icon: FileOutput, labelKey: "tabFile", showLabel: true },
  { value: "chat", icon: MessageSquare, labelKey: "tabChat", showLabel: true },
]

export function MainToolbar() {
  const t = useTranslations("thesisEditor.shared")
  const tCommon = useTranslations("common")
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
          {leftTabs.map(({ value, icon: Icon, labelKey, showLabel, errorTypes }) => {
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
                      {showLabel ? <span className="text-xs">{t(labelKey)}</span> : null}
                    </span>
                  </TooltipTrigger>
                  <TooltipContent side="bottom">
                    <p>{t(labelKey)}</p>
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
        label={tCommon("save")}
        onClick={async () => await handleSave()}
      />

      <div className="ml-auto flex items-center gap-2">
        <UserMenuButton />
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
          {rightTabs.map(({ value, icon: Icon, labelKey, showLabel }) => (
            <TabsTrigger key={value} value={value}>
              <Tooltip>
                <TooltipTrigger asChild>
                  <span className="flex items-center gap-1.5">
                    <Icon className="h-4 w-4" />
                    {showLabel ? <span className="text-xs">{t(labelKey)}</span> : null}
                  </span>
                </TooltipTrigger>
                <TooltipContent side="bottom">
                  <p>{t(labelKey)}</p>
                </TooltipContent>
              </Tooltip>
            </TabsTrigger>
          ))}
        </TabsList>
      </Tabs>
    </div>
  )
}
