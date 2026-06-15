"use client"

import {
  Eye,
  FileOutput,
  MessageSquare,
  PanelRightClose,
  PanelRightOpen,
  Pencil,
} from "lucide-react"
import { memo } from "react"

import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import { SidebarTrigger } from "@/components/ui/sidebar"
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { SaveStatus } from "@/features/thesis-editor/components/shared/save-status"
import type { SideView } from "@/features/thesis-editor/components/types"
import { isSideView } from "@/features/thesis-editor/components/types"
import { useEditorTabs } from "@/features/thesis-editor/hooks/thesis/use-editor-tabs"

interface ViewTabConfig {
  value: SideView
  icon: React.ElementType
  labelKey: string
}

const viewTabs: ViewTabConfig[] = [
  { value: "preview", icon: Eye, labelKey: "tabPreview" },
  { value: "docx", icon: FileOutput, labelKey: "tabFile" },
  { value: "chat", icon: MessageSquare, labelKey: "tabChat" },
]

interface TopBarProps {
  title: string
}

// Minimal top bar: document identity + save state on the left, view
// switching on the right. Everything else lives in the icon rail.
// Memoized + title passed as a prop (not pulled from the per-keystroke thesis
// context) so editing the body doesn't re-render the bar; SaveStatus keeps its
// own store subscription and still updates independently.
function TopBarBase({ title }: TopBarProps) {
  const t = useTranslations("thesisEditor.shared")
  const { sideView, setSideView } = useEditorTabs()

  const isPanelOpen = sideView !== "off"

  return (
    <header className="flex w-full flex-wrap items-center gap-x-3 gap-y-1 px-3 py-1.5 md:flex-nowrap">
      <div className="flex min-w-0 flex-1 items-center gap-2">
        <SidebarTrigger className="-ml-1 shrink-0" />
        <h1 className="truncate text-sm font-medium" title={title}>
          {title}
        </h1>
        <SaveStatus />
      </div>

      <div className="flex items-center gap-1">
        {/* On small screens the editor itself becomes one of the views */}
        <Tabs
          value={isPanelOpen ? sideView : "off"}
          onValueChange={(value) => {
            if (isSideView(value)) setSideView(value)
          }}
        >
          <TabsList className="h-8">
            <TabsTrigger className="md:hidden" value="off">
              <span className="flex items-center gap-1.5">
                <Pencil className="h-4 w-4" />
                <span className="text-xs">{t("tabEdit")}</span>
              </span>
            </TabsTrigger>
            {viewTabs.map(({ value, icon: Icon, labelKey }) => (
              <TabsTrigger key={value} value={value}>
                <span className="flex items-center gap-1.5">
                  <Icon className="h-4 w-4" />
                  <span className="text-xs">{t(labelKey)}</span>
                </span>
              </TabsTrigger>
            ))}
          </TabsList>
        </Tabs>

        <Tooltip>
          <TooltipTrigger asChild>
            <Button
              className="hidden md:inline-flex"
              size="icon"
              variant="ghost"
              onClick={() => {
                setSideView(isPanelOpen ? "off" : "preview")
              }}
            >
              {isPanelOpen ? (
                <PanelRightClose className="h-4 w-4" />
              ) : (
                <PanelRightOpen className="h-4 w-4" />
              )}
              <span className="sr-only">{isPanelOpen ? t("collapsePanel") : t("expandPanel")}</span>
            </Button>
          </TooltipTrigger>
          <TooltipContent side="bottom">
            <p>{isPanelOpen ? t("collapsePanel") : t("expandPanel")}</p>
          </TooltipContent>
        </Tooltip>
      </div>
    </header>
  )
}

export const TopBar = memo(TopBarBase)
