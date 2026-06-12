import { Bot, Building2, ListChecks, Settings } from "lucide-react"

import type { LucideIcon } from "lucide-react"

export interface SettingsNavItem {
  title: string
  href: string
  icon: LucideIcon
}

// Single source of truth for settings navigation — consumed by both the
// sidebar menu and the breadcrumb labels.
export const SETTINGS_NAV_ITEMS: SettingsNavItem[] = [
  { title: "General", href: "/settings/general", icon: Settings },
  { title: "LLM Provider", href: "/settings/provider", icon: Bot },
  { title: "Affiliation", href: "/settings/affiliation", icon: Building2 },
  { title: "Custom Rules", href: "/settings/rules", icon: ListChecks },
]
