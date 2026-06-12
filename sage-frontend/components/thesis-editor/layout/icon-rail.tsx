"use client"

import { BookOpen, Edit, FileText, Home, ImageIcon, SlidersHorizontal } from "lucide-react"
import { useTranslations } from "next-intl"

import Link from "next/link"

import { UserMenuButton } from "@/components/layout/user-menu-button"
import type { EditorPane } from "@/components/thesis-editor/types"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Separator } from "@/components/ui/separator"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { useEditorTabs } from "@/hooks/thesis/use-editor-tabs"
import { useIsMobile } from "@/hooks/use-mobile"
import { cn } from "@/lib/utils"
import { useValidationStore } from "@/store"

interface PaneItemConfig {
  pane: EditorPane
  icon: React.ElementType
  labelKey: string
  errorTypes?: string[]
}

// labelKey is resolved with t() in the thesisEditor.shared namespace
const paneItems: PaneItemConfig[] = [
  { pane: "editor", icon: Edit, labelKey: "tabContent" },
  {
    pane: "info",
    icon: FileText,
    labelKey: "tabInfo",
    errorTypes: ["title", "authors", "keywords"],
  },
  { pane: "references", icon: BookOpen, labelKey: "tabReferences", errorTypes: ["references"] },
  { pane: "images", icon: ImageIcon, labelKey: "tabImages" },
  { pane: "output", icon: SlidersHorizontal, labelKey: "tabOutput" },
]

// Overleaf-style vertical icon rail: navigation and occasional tools live
// here so the top bar and the writing surface stay minimal.
export function IconRail() {
  const t = useTranslations("thesisEditor.shared")
  const { pane, setPane, sideView, setSideView } = useEditorTabs()
  const errors = useValidationStore(state => state.errors)
  const isMobile = useIsMobile()

  const handlePaneClick = (target: EditorPane) => {
    setPane(target)
    // On mobile the side view covers the whole surface; reveal the pane
    if (isMobile && sideView !== "off") {
      setSideView("off")
    }
  }

  return (
    <aside className="flex h-full w-12 shrink-0 flex-col items-center gap-1 overflow-y-auto py-2">
      <Tooltip>
        <TooltipTrigger asChild>
          <Button asChild size="icon" variant="ghost">
            <Link href="/">
              <Home className="h-4 w-4" />
              <span className="sr-only">{t("backToHome")}</span>
            </Link>
          </Button>
        </TooltipTrigger>
        <TooltipContent side="right">
          <p>{t("backToHome")}</p>
        </TooltipContent>
      </Tooltip>

      <Separator className="my-1 w-8" />

      {paneItems.map(({ pane: target, icon: Icon, labelKey, errorTypes }) => {
        const errorCount = errorTypes ? errors.filter(e => errorTypes.includes(e.type)).length : 0

        return (
          <Tooltip key={target}>
            <TooltipTrigger asChild>
              <Button
                size="icon"
                variant="ghost"
                className={cn(
                  "relative",
                  pane === target && "bg-accent text-accent-foreground"
                )}
                onClick={() => {
                  handlePaneClick(target)
                }}
              >
                <Icon className={cn("h-4 w-4", errorCount > 0 && "text-red-500")} />
                {errorCount > 0 ? (
                  <Badge
                    className="absolute -right-0.5 -top-0.5 flex h-4 w-4 items-center justify-center rounded-full p-0 text-[10px]"
                    variant="destructive"
                  >
                    {errorCount}
                  </Badge>
                ) : null}
                <span className="sr-only">{t(labelKey)}</span>
              </Button>
            </TooltipTrigger>
            <TooltipContent side="right">
              <p>{t(labelKey)}</p>
            </TooltipContent>
          </Tooltip>
        )
      })}

      <div className="flex-1" />

      <UserMenuButton />
    </aside>
  )
}
