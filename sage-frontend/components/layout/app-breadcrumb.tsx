"use client"

import { Fragment } from "react"

import Link from "next/link"
import { usePathname } from "next/navigation"

import { SETTINGS_NAV_ITEMS } from "@/components/layout/settings-nav"
import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from "@/components/ui/breadcrumb"

interface Crumb {
  label: string
  href?: string
}

const getCrumbs = (pathname: string): Crumb[] => {
  const settingsLabel = SETTINGS_NAV_ITEMS.find(item => item.href === pathname)?.title
  if (settingsLabel !== undefined) {
    return [{ label: "Home", href: "/" }, { label: "Settings" }, { label: settingsLabel }]
  }
  return [{ label: "Home" }]
}

const CrumbContent = ({ crumb, isCurrent }: { crumb: Crumb; isCurrent: boolean }) => {
  if (isCurrent) {
    return <BreadcrumbPage>{crumb.label}</BreadcrumbPage>
  }
  if (crumb.href) {
    return (
      <BreadcrumbLink asChild>
        <Link href={crumb.href}>{crumb.label}</Link>
      </BreadcrumbLink>
    )
  }
  return <>{crumb.label}</>
}

export function AppBreadcrumb() {
  const pathname = usePathname()
  const crumbs = getCrumbs(pathname)
  const lastIndex = crumbs.length - 1

  return (
    <Breadcrumb>
      <BreadcrumbList>
        {crumbs.map((crumb, index) => (
          <Fragment key={crumb.label}>
            {index > 0 ? <BreadcrumbSeparator className="hidden md:block" /> : null}
            <BreadcrumbItem className={index < lastIndex ? "hidden md:block" : undefined}>
              <CrumbContent crumb={crumb} isCurrent={index === lastIndex} />
            </BreadcrumbItem>
          </Fragment>
        ))}
      </BreadcrumbList>
    </Breadcrumb>
  )
}
