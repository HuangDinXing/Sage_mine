"use client"

import { useTransition } from "react"

import { useLocale, useTranslations } from "next-intl"

import { useRouter } from "next/navigation"

import { Field, FieldContent, FieldDescription, FieldLabel } from "@/components/ui/field"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { setUserLocale } from "@/i18n/actions"
import { isLocale, LOCALE_LABELS, locales } from "@/i18n/config"

// Object.entries avoids a dynamic LOCALE_LABELS[key] lookup (object-injection).
const localeLabels = new Map<string, string>(Object.entries(LOCALE_LABELS))

// Applies immediately via cookie + refresh, so it stays outside the
// save-button / unsaved-changes flow used by the other settings.
export const UiLanguageField = () => {
  const t = useTranslations("settings.general")
  const locale = useLocale()
  const router = useRouter()
  const [isPending, startTransition] = useTransition()

  return (
    <Field orientation="responsive">
      <FieldContent>
        <FieldLabel htmlFor="ui-language-select">{t("uiLanguageLabel")}</FieldLabel>
        <FieldDescription>{t("uiLanguageDescription")}</FieldDescription>
      </FieldContent>
      <Select
        disabled={isPending}
        value={locale}
        onValueChange={(v) => {
          if (isLocale(v) && v !== locale) {
            startTransition(async () => {
              await setUserLocale(v)
              router.refresh()
            })
          }
        }}
      >
        <SelectTrigger className="min-w-[180px]" id="ui-language-select">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          {locales.map((key) => (
            <SelectItem key={key} value={key}>
              {localeLabels.get(key) ?? key}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
    </Field>
  )
}
