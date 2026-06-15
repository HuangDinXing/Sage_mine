import { Bot, Building2, ListChecks, Settings } from "lucide-react"

import type { LucideIcon } from "lucide-react"

export interface SettingsNavItem {
  titleKey: string
  href: string
  icon: LucideIcon
}

// Single source of truth for settings navigation — consumed by both the
// sidebar menu and the breadcrumb labels. Titles are stored as next-intl
// message keys and resolved by consumers via useTranslations.
export const SETTINGS_NAV_ITEMS: SettingsNavItem[] = [
  { titleKey: "nav.settingsGeneral", href: "/settings/general", icon: Settings },
  { titleKey: "nav.settingsProvider", href: "/settings/provider", icon: Bot },
  { titleKey: "nav.settingsAffiliation", href: "/settings/affiliation", icon: Building2 },
  { titleKey: "nav.settingsRules", href: "/settings/rules", icon: ListChecks },
]
