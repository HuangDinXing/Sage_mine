"use client"

import { useState } from "react"

import { Keyboard } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"

export interface KeyboardShortcut {
  keys: string[]
  description: string
  category: "formatting" | "navigation" | "editing" | "other"
}

export const KEYBOARD_SHORTCUTS: KeyboardShortcut[] = [
  // Formatting shortcuts (actually implemented in CodeMirror)
  { keys: ["Ctrl", "B"], description: "Bold text", category: "formatting" },
  { keys: ["Ctrl", "I"], description: "Italic text", category: "formatting" },
  { keys: ["Ctrl", "1"], description: "Heading 1", category: "formatting" },
  { keys: ["Ctrl", "2"], description: "Heading 2", category: "formatting" },
  { keys: ["Ctrl", "3"], description: "Heading 3", category: "formatting" },

  // Editing shortcuts (actually implemented)
  { keys: ["Ctrl", "S"], description: "Save document", category: "editing" },
  { keys: ["Ctrl", "Z"], description: "Undo", category: "editing" },
  { keys: ["Ctrl", "Y"], description: "Redo", category: "editing" },
  { keys: ["Ctrl", "Shift", "Z"], description: "Redo (alternative)", category: "editing" },
  { keys: ["Ctrl", "F"], description: "Find in document", category: "editing" },
  { keys: ["Tab"], description: "Indent", category: "editing" },
  { keys: ["Shift", "Tab"], description: "Unindent", category: "editing" },
]

export function KeyboardShortcutsHelp() {
  const [open, setOpen] = useState(false)

  // Group shortcuts by category
  const formatShortcuts = KEYBOARD_SHORTCUTS.filter(s => s.category === "formatting")
  const editShortcuts = KEYBOARD_SHORTCUTS.filter(s => s.category === "editing")

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <TooltipProvider>
        <Tooltip>
          <TooltipTrigger asChild>
            <DialogTrigger asChild>
              <Button className="h-8 w-8" size="icon" variant="ghost">
                <Keyboard className="h-4 w-4" />
                <span className="sr-only">Keyboard Shortcuts</span>
              </Button>
            </DialogTrigger>
          </TooltipTrigger>
          <TooltipContent>
            <p>Keyboard Shortcuts</p>
          </TooltipContent>
        </Tooltip>
      </TooltipProvider>

      <DialogContent className="max-h-[80vh] overflow-y-auto sm:max-w-[600px]">
        <DialogHeader>
          <DialogTitle>Keyboard Shortcuts</DialogTitle>
        </DialogHeader>

        <div className="py-4">
          {formatShortcuts.length > 0 && (
            <>
              <h3 className="mb-2 text-lg font-medium">Formatting</h3>
              <div className="mb-6 grid grid-cols-1 gap-2">
                {formatShortcuts.map((shortcut, index) => (
                  <div key={index} className="flex items-center justify-between">
                    <span>{shortcut.description}</span>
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
              <h3 className="mb-2 text-lg font-medium">Editing</h3>
              <div className="mb-6 grid grid-cols-1 gap-2">
                {editShortcuts.map((shortcut, index) => (
                  <div key={index} className="flex items-center justify-between">
                    <span>{shortcut.description}</span>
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
              Note: On macOS, use{" "}
              <kbd className="rounded-md border border-gray-200 bg-gray-100 px-1 py-0.5 text-xs font-semibold dark:border-gray-600 dark:bg-gray-700">
                ⌘
              </kbd>{" "}
              (Command) instead of{" "}
              <kbd className="rounded-md border border-gray-200 bg-gray-100 px-1 py-0.5 text-xs font-semibold dark:border-gray-600 dark:bg-gray-700">
                Ctrl
              </kbd>
            </p>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  )
}
