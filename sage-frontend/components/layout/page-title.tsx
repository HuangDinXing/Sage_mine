"use client"

import { useTranslations } from "next-intl"

import { usePathname } from "next/navigation"

import { SETTINGS_NAV_ITEMS } from "@/components/layout/settings-nav"

const getPageTitleKey = (pathname: string): string => {
  if (/^\/thesis\/[^/]+\/analysis$/.test(pathname)) return "analysis.reportTitle"
  return SETTINGS_NAV_ITEMS.find((item) => item.href === pathname)?.titleKey ?? "nav.home"
}

// Page title shown in the top header bar next to the sidebar trigger,
// following the shadcn dashboard-01 site-header layout.
export const PageTitle = () => {
  const pathname = usePathname()
  const t = useTranslations()

  return <h1 className="text-base font-medium">{t(getPageTitleKey(pathname))}</h1>
}
