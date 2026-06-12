"use client"

import { Label } from "@/components/ui/label"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import type { Language } from "@/types/user-config"
import { isLanguage, LANGUAGE_LABELS, LANGUAGE_OPTIONS } from "@/types/user-config"

export const LanguageSection = ({
  language,
  setLanguage,
}: {
  language: Language
  setLanguage: (l: Language) => void
}) => (
  <div className="space-y-2">
    <Label htmlFor="language-select">AI Agent Output Language</Label>
    <Select
      value={language}
      onValueChange={v => {
        if (isLanguage(v)) {
          setLanguage(v)
        }
      }}
    >
      <SelectTrigger className="w-full" id="language-select">
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        {LANGUAGE_OPTIONS.map(key => (
          <SelectItem key={key} value={key}>
            {LANGUAGE_LABELS[key as Language]}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
    <p className="text-sm text-muted-foreground">
      Select the language the AI Agent will use for responses
    </p>
  </div>
)
