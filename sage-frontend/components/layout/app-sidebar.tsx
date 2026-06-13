"use client"

import {
  BookOpen,
  Edit,
  FileText,
  GraduationCap,
  Home,
  ImageIcon,
  SlidersHorizontal,
} from "lucide-react"
import { useTranslations } from "next-intl"

import Link from "next/link"
import { usePathname } from "next/navigation"

import { NavUser } from "@/components/layout/nav-user"
import { SETTINGS_NAV_ITEMS } from "@/components/layout/settings-nav"
import type { EditorPane } from "@/components/thesis-editor/types"
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuBadge,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar"
import { useEditorTabs } from "@/hooks/thesis/use-editor-tabs"
import { useValidationStore } from "@/store"

interface PaneItemConfig {
  pane: EditorPane
  icon: React.ElementType
  labelKey: string
  errorTypes?: string[]
}

// labelKey is resolved with t() in the thesisEditor.shared namespace. This is
// the single source for the editor's pane navigation, now surfaced through the
// shared sidebar so the editor reads as a contextual extension of the same nav.
const PANE_ITEMS: PaneItemConfig[] = [
  { pane: "editor", icon: Edit, labelKey: "tabContent" },
  { pane: "info", icon: FileText, labelKey: "tabInfo", errorTypes: ["title", "authors", "keywords"] },
  { pane: "references", icon: BookOpen, labelKey: "tabReferences", errorTypes: ["references"] },
  { pane: "images", icon: ImageIcon, labelKey: "tabImages" },
  { pane: "output", icon: SlidersHorizontal, labelKey: "tabOutput" },
]

// The thesis pane navigation only renders inside the editor route. It is split
// into its own component so the editor-only hooks (URL pane state, validation
// store) don't run on the home/settings pages that also use this sidebar.
function ThesisPaneNav() {
  const t = useTranslations("thesisEditor.shared")
  const tNav = useTranslations("nav")
  const { pane, setPane } = useEditorTabs()
  const errors = useValidationStore(state => state.errors)

  return (
    <SidebarGroup>
      <SidebarGroupLabel>{tNav("thesis")}</SidebarGroupLabel>
      <SidebarGroupContent>
          <SidebarMenu>
            {PANE_ITEMS.map(({ pane: target, icon: Icon, labelKey, errorTypes }) => {
              const errorCount = errorTypes
                ? errors.filter(e => errorTypes.includes(e.type)).length
                : 0

              return (
                <SidebarMenuItem key={target}>
                  <SidebarMenuButton
                    isActive={pane === target}
                    tooltip={t(labelKey)}
                    onClick={() => {
                      setPane(target)
                    }}
                  >
                    <Icon className={errorCount > 0 ? "text-red-500" : undefined} />
                    <span>{t(labelKey)}</span>
                  </SidebarMenuButton>
                  {errorCount > 0 ? (
                    <SidebarMenuBadge className="bg-destructive text-destructive-foreground">
                      {errorCount}
                    </SidebarMenuBadge>
                  ) : null}
                </SidebarMenuItem>
              )
            })}
          </SidebarMenu>
        </SidebarGroupContent>
      </SidebarGroup>
  )
}

export function AppSidebar() {
  const pathname = usePathname()
  const t = useTranslations()

  // The thesis editor lives at /thesis/[id] exactly (the analysis page has an
  // extra segment and keeps the plain nav).
  const isEditor = /^\/thesis\/[^/]+$/u.test(pathname)

  return (
    <Sidebar collapsible="icon" variant="inset">
      <SidebarHeader>
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton asChild size="lg" tooltip="Sage">
              <Link href="/">
                <div className="flex aspect-square size-8 items-center justify-center rounded-lg bg-sidebar-primary text-sidebar-primary-foreground">
                  <GraduationCap className="size-4" />
                </div>
                <div className="grid flex-1 text-left text-sm leading-tight">
                  <span className="truncate font-semibold">Sage</span>
                  <span className="truncate text-xs">{t("nav.appSubtitle")}</span>
                </div>
              </Link>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarHeader>

      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupContent>
            <SidebarMenu>
              <SidebarMenuItem>
                <SidebarMenuButton asChild isActive={pathname === "/"} tooltip={t("nav.home")}>
                  <Link href="/">
                    <Home />
                    <span>{t("nav.home")}</span>
                  </Link>
                </SidebarMenuButton>
              </SidebarMenuItem>
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>

        {isEditor ? <ThesisPaneNav /> : null}

        {isEditor ? null : (
          <SidebarGroup>
            <SidebarGroupLabel>{t("nav.settings")}</SidebarGroupLabel>
            <SidebarGroupContent>
              <SidebarMenu>
                {SETTINGS_NAV_ITEMS.map(item => (
                  <SidebarMenuItem key={item.href}>
                    <SidebarMenuButton
                      asChild
                      isActive={pathname === item.href}
                      tooltip={t(item.titleKey)}
                    >
                      <Link href={item.href}>
                        <item.icon />
                        <span>{t(item.titleKey)}</span>
                      </Link>
                    </SidebarMenuButton>
                  </SidebarMenuItem>
                ))}
              </SidebarMenu>
            </SidebarGroupContent>
          </SidebarGroup>
        )}
      </SidebarContent>

      <SidebarFooter>
        <NavUser />
      </SidebarFooter>
    </Sidebar>
  )
}
