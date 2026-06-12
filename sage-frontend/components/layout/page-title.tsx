"use client"

import { usePathname } from "next/navigation"

import { SETTINGS_NAV_ITEMS } from "@/components/layout/settings-nav"

const getPageTitle = (pathname: string): string =>
  SETTINGS_NAV_ITEMS.find(item => item.href === pathname)?.title ?? "Home"

// Page title shown in the top header bar next to the sidebar trigger,
// following the shadcn dashboard-01 site-header layout.
export const PageTitle = () => {
  const pathname = usePathname()

  return <h1 className="text-base font-medium">{getPageTitle(pathname)}</h1>
}
