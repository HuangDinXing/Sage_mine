"use client"

import { useTranslations } from "next-intl"

import { Field, FieldContent, FieldDescription, FieldLabel } from "@/components/ui/field"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import type { Language } from "@/features/settings/types/user-config"
import {
  isLanguage,
  LANGUAGE_LABELS,
  LANGUAGE_OPTIONS,
} from "@/features/settings/types/user-config"

export const AppLanguageField = ({
  language,
  setLanguage,
}: {
  language: Language
  setLanguage: (l: Language) => void
}) => {
  const t = useTranslations("settings.general")

  return (
    <Field orientation="responsive">
      <FieldContent>
        <FieldLabel htmlFor="language-select">{t("outputLanguageLabel")}</FieldLabel>
        <FieldDescription>{t("outputLanguageDescription")}</FieldDescription>
      </FieldContent>
      <Select
        value={language}
        onValueChange={(v) => {
          if (isLanguage(v)) {
            setLanguage(v)
          }
        }}
      >
        <SelectTrigger className="min-w-[180px]" id="language-select">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          {LANGUAGE_OPTIONS.map((key) => (
            <SelectItem key={key} value={key}>
              {LANGUAGE_LABELS[key as Language]}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </Field>
  )
}
