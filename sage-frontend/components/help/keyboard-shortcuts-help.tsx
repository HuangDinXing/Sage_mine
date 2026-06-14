"use client"

import { useState } from "react"

import { Keyboard } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"

export interface KeyboardShortcut {
  keys: string[]
  descriptionId: string
  category: "formatting" | "navigation" | "editing" | "other"
}

export const KEYBOARD_SHORTCUTS: KeyboardShortcut[] = [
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
        </DialogHeader>

        <div className="py-4">
          {formatShortcuts.length > 0 && (
            <>
              <h3 className="mb-2 text-lg font-medium">{t("shortcutsFormattingHeading")}</h3>
              <div className="mb-6 grid grid-cols-1 gap-2">
                {formatShortcuts.map((shortcut, index) => (
                  <div key={index} className="flex items-center justify-between">
                    <span>{t(shortcut.descriptionId)}</span>
                    <div className="flex gap-1">
                      {shortcut.keys.map((key, keyIndex) => (
                        <kbd
                          key={keyIndex}
                          className="rounded-md border border-gray-200 bg-gray-100 px-2 py-1 text-xs font-semibold text-gray-800 dark:border-gray-600 dark:bg-gray-700 dark:text-gray-100"
                        >
                          {key}
                        </kbd>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </>
          )}

          {editShortcuts.length > 0 && (
            <>
              <h3 className="mb-2 text-lg font-medium">{t("shortcutsEditingHeading")}</h3>
              <div className="mb-6 grid grid-cols-1 gap-2">
                {editShortcuts.map((shortcut, index) => (
                  <div key={index} className="flex items-center justify-between">
                    <span>{t(shortcut.descriptionId)}</span>
                    <div className="flex gap-1">
                      {shortcut.keys.map((key, keyIndex) => (
                        <kbd
                          key={keyIndex}
                          className="rounded-md border border-gray-200 bg-gray-100 px-2 py-1 text-xs font-semibold text-gray-800 dark:border-gray-600 dark:bg-gray-700 dark:text-gray-100"
                        >
                          {key}
                        </kbd>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </>
          )}

          <div className="mt-6 text-sm text-muted-foreground">
            <p>
              {t.rich("shortcutsMacNote", {
                cmd: (chunks) => (
                  <kbd className="rounded-md border border-gray-200 bg-gray-100 px-1 py-0.5 text-xs font-semibold dark:border-gray-600 dark:bg-gray-700">
                    {chunks}
                  </kbd>
                ),
                ctrl: (chunks) => (
                  <kbd className="rounded-md border border-gray-200 bg-gray-100 px-1 py-0.5 text-xs font-semibold dark:border-gray-600 dark:bg-gray-700">
                    {chunks}
                  </kbd>
                ),
              })}
            </p>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  )
}
