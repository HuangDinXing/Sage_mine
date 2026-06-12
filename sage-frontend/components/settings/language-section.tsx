"use client"

import { Field, FieldContent, FieldDescription, FieldLabel } from "@/components/ui/field"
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
  <Field orientation="responsive">
    <FieldContent>
      <FieldLabel htmlFor="language-select">Output Language</FieldLabel>
      <FieldDescription>The language the AI Agent will use for responses</FieldDescription>
    </FieldContent>
    <Select
      value={language}
      onValueChange={v => {
        if (isLanguage(v)) {
          setLanguage(v)
        }
      }}
    >
      <SelectTrigger className="min-w-[180px]" id="language-select">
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
  </Field>
)
