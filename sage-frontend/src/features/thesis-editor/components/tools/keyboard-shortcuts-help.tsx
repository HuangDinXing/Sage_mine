"use client"

import type { ReactNode } from "react"
import { useState } from "react"

import { Keyboard } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"

interface KeyboardShortcut {
  keys: string[]
  descriptionId: string
  category: "formatting" | "navigation" | "editing" | "other"
}

const KEYBOARD_SHORTCUTS: KeyboardShortcut[] = [
  // Formatting shortcuts (actually implemented in CodeMirror)
  { keys: ["Ctrl", "B"], descriptionId: "shortcutBold", category: "formatting" },
  { keys: ["Ctrl", "I"], descriptionId: "shortcutItalic", category: "formatting" },
  { keys: ["Ctrl", "1"], descriptionId: "shortcutHeading1", category: "formatting" },
  { keys: ["Ctrl", "2"], descriptionId: "shortcutHeading2", category: "formatting" },
  { keys: ["Ctrl", "3"], descriptionId: "shortcutHeading3", category: "formatting" },

  // Editing shortcuts (actually implemented)
  { keys: ["Ctrl", "S"], descriptionId: "shortcutSave", category: "editing" },
  { keys: ["Ctrl", "Z"], descriptionId: "shortcutUndo", category: "editing" },
  { keys: ["Ctrl", "Y"], descriptionId: "shortcutRedo", category: "editing" },
  { keys: ["Ctrl", "Shift", "Z"], descriptionId: "shortcutRedoAlt", category: "editing" },
  { keys: ["Ctrl", "F"], descriptionId: "shortcutFind", category: "editing" },
  { keys: ["Tab"], descriptionId: "shortcutIndent", category: "editing" },
  { keys: ["Shift", "Tab"], descriptionId: "shortcutUnindent", category: "editing" },
]

const ShortcutKeys = ({ keys }: { keys: string[] }) => (
  <div className="flex gap-1">
    {keys.map((key) => (
      <kbd
        key={key}
        className="rounded-md border border-gray-200 bg-gray-100 px-2 py-1 text-xs font-semibold text-gray-800 dark:border-gray-600 dark:bg-gray-700 dark:text-gray-100"
      >
        {key}
      </kbd>
    ))}
  </div>
)

const ShortcutGroup = ({
  heading,
  shortcuts,
  describe,
}: {
  heading: string
  shortcuts: KeyboardShortcut[]
  describe: (id: string) => string
}) => {
  if (shortcuts.length === 0) return null

  return (
    <>
      <h3 className="mb-2 text-lg font-medium">{heading}</h3>
      <div className="mb-6 grid grid-cols-1 gap-2">
        {shortcuts.map((shortcut) => (
          <div key={shortcut.descriptionId} className="flex items-center justify-between">
            <span>{describe(shortcut.descriptionId)}</span>
            <ShortcutKeys keys={shortcut.keys} />
          </div>
        ))}
      </div>
    </>
  )
}

// Module-level so the t.rich tag isn't re-created per render (no-unstable-nested-components).
const KbdChunk = (chunks: ReactNode): ReactNode => (
  <kbd className="rounded-md border border-gray-200 bg-gray-100 px-1 py-0.5 text-xs font-semibold dark:border-gray-600 dark:bg-gray-700">
    {chunks}
  </kbd>
)

export function KeyboardShortcutsHelp() {
  const [open, setOpen] = useState(false)
  const t = useTranslations("thesisEditor.shared")

  // Group shortcuts by category
  const formatShortcuts = KEYBOARD_SHORTCUTS.filter((s) => s.category === "formatting")
  const editShortcuts = KEYBOARD_SHORTCUTS.filter((s) => s.category === "editing")

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <Tooltip>
        <TooltipTrigger asChild>
          <DialogTrigger asChild>
            <Button className="h-8 w-8" size="icon" variant="ghost">
              <Keyboard className="h-4 w-4" />
              <span className="sr-only">{t("keyboardShortcutsTitle")}</span>
            </Button>
          </DialogTrigger>
        </TooltipTrigger>
        <TooltipContent>
          <p>{t("keyboardShortcutsTitle")}</p>
        </TooltipContent>
      </Tooltip>

      <DialogContent className="max-h-[80vh] overflow-y-auto sm:max-w-[600px]">
        <DialogHeader>
          <DialogTitle>{t("keyboardShortcutsTitle")}</DialogTitle>
          <DialogDescription>{t("keyboardShortcutsDescription")}</DialogDescription>
        </DialogHeader>

        <div className="py-4">
          <ShortcutGroup
            describe={(id) => t(id)}
            heading={t("shortcutsFormattingHeading")}
            shortcuts={formatShortcuts}
          />
          <ShortcutGroup
            describe={(id) => t(id)}
            heading={t("shortcutsEditingHeading")}
            shortcuts={editShortcuts}
          />

          <div className="mt-6 text-sm text-muted-foreground">
            <p>{t.rich("shortcutsMacNote", { cmd: KbdChunk, ctrl: KbdChunk })}</p>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  )
}
