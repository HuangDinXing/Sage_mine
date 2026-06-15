"use client"

import { useEffect, useState } from "react"

import { Home, Languages, Moon, Monitor, Sun } from "lucide-react"
import { useTranslations } from "next-intl"
import { useTheme } from "next-themes"

import { useRouter } from "next/navigation"

import { useGuardedNavigate } from "@/components/layout/unsaved-changes-guard"
import {
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
  CommandSeparator,
} from "@/components/ui/command"
import { SETTINGS_NAV_ITEMS } from "@/features/settings"
import { setUserLocale } from "@/i18n/actions"
import { LOCALE_LABELS, locales } from "@/i18n/config"

// Global Ctrl/Cmd+K palette for quick navigation and theme switching.
// Navigation goes through useGuardedNavigate so the unsaved-changes
// confirmation still applies.
export const CommandPalette = () => {
  const [open, setOpen] = useState(false)
  const navigate = useGuardedNavigate()
  const { setTheme } = useTheme()
  const router = useRouter()
  const t = useTranslations("commandPalette")
  const tNav = useTranslations()

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "k" && (event.metaKey || event.ctrlKey)) {
        event.preventDefault()
        setOpen((current) => !current)
      }
    }
    document.addEventListener("keydown", handleKeyDown)
    return () => {
      document.removeEventListener("keydown", handleKeyDown)
    }
  }, [])

  const runCommand = (action: () => void) => {
    setOpen(false)
    action()
  }

  const changeLocale = async (locale: (typeof locales)[number]) => {
    await setUserLocale(locale)
    router.refresh()
  }

  return (
    <CommandDialog open={open} onOpenChange={setOpen}>
      <CommandInput placeholder={t("inputPlaceholder")} />
      <CommandList>
        <CommandEmpty>{t("noResults")}</CommandEmpty>
        <CommandGroup heading={t("navigationGroup")}>
          <CommandItem
            onSelect={() => {
              runCommand(() => {
                navigate("/")
              })
            }}
          >
            <Home className="mr-2 h-4 w-4" />
            {t("home")}
          </CommandItem>
          {SETTINGS_NAV_ITEMS.map((item) => (
            <CommandItem
              key={item.href}
              onSelect={() => {
                runCommand(() => {
                  navigate(item.href)
                })
              }}
            >
              <item.icon className="mr-2 h-4 w-4" />
              {tNav(item.titleKey)}
            </CommandItem>
          ))}
        </CommandGroup>
        <CommandSeparator />
        <CommandGroup heading={t("themeGroup")}>
          <CommandItem
            onSelect={() => {
              runCommand(() => {
                setTheme("light")
              })
            }}
          >
            <Sun className="mr-2 h-4 w-4" />
            {t("themeLight")}
          </CommandItem>
          <CommandItem
            onSelect={() => {
              runCommand(() => {
                setTheme("dark")
              })
            }}
          >
            <Moon className="mr-2 h-4 w-4" />
            {t("themeDark")}
          </CommandItem>
          <CommandItem
            onSelect={() => {
              runCommand(() => {
                setTheme("system")
              })
            }}
          >
            <Monitor className="mr-2 h-4 w-4" />
            {t("themeSystem")}
          </CommandItem>
        </CommandGroup>
        <CommandSeparator />
        <CommandGroup heading={t("language")}>
          {locales.map((locale) => (
            <CommandItem
              key={locale}
              onSelect={() => {
                runCommand(() => {
                  changeLocale(locale).catch(() => {
                    // locale change failures are non-critical; ignore
                  })
                })
              }}
            >
              <Languages className="mr-2 h-4 w-4" />
              {/* eslint-disable-next-line security/detect-object-injection -- locale comes from the typed locales list */}
              {LOCALE_LABELS[locale]}
            </CommandItem>
          ))}
        </CommandGroup>
      </CommandList>
    </CommandDialog>
  )
}
