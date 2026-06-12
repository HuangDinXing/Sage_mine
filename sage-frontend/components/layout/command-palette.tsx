"use client"

import { useEffect, useState } from "react"

import { Home, Moon, Monitor, Sun } from "lucide-react"
import { useTheme } from "next-themes"

import { SETTINGS_NAV_ITEMS } from "@/components/layout/settings-nav"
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

// Global Ctrl/Cmd+K palette for quick navigation and theme switching.
// Navigation goes through useGuardedNavigate so the unsaved-changes
// confirmation still applies.
export const CommandPalette = () => {
  const [open, setOpen] = useState(false)
  const navigate = useGuardedNavigate()
  const { setTheme } = useTheme()

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "k" && (event.metaKey || event.ctrlKey)) {
        event.preventDefault()
        setOpen(current => !current)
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

  return (
    <CommandDialog open={open} onOpenChange={setOpen}>
      <CommandInput placeholder="Type a command or search..." />
      <CommandList>
        <CommandEmpty>No results found.</CommandEmpty>
        <CommandGroup heading="Navigation">
          <CommandItem
            onSelect={() => {
              runCommand(() => {
                navigate("/")
              })
            }}
          >
            <Home className="mr-2 h-4 w-4" />
            Home
          </CommandItem>
          {SETTINGS_NAV_ITEMS.map(item => (
            <CommandItem
              key={item.href}
              onSelect={() => {
                runCommand(() => {
                  navigate(item.href)
                })
              }}
            >
              <item.icon className="mr-2 h-4 w-4" />
              {item.title}
            </CommandItem>
          ))}
        </CommandGroup>
        <CommandSeparator />
        <CommandGroup heading="Theme">
          <CommandItem
            onSelect={() => {
              runCommand(() => {
                setTheme("light")
              })
            }}
          >
            <Sun className="mr-2 h-4 w-4" />
            Light
          </CommandItem>
          <CommandItem
            onSelect={() => {
              runCommand(() => {
                setTheme("dark")
              })
            }}
          >
            <Moon className="mr-2 h-4 w-4" />
            Dark
          </CommandItem>
          <CommandItem
            onSelect={() => {
              runCommand(() => {
                setTheme("system")
              })
            }}
          >
            <Monitor className="mr-2 h-4 w-4" />
            System
          </CommandItem>
        </CommandGroup>
      </CommandList>
    </CommandDialog>
  )
}
