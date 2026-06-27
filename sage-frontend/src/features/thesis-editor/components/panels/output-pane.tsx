"use client"

import { useRef, useState } from "react"

import { useTranslations } from "next-intl"

import {
  Field,
  FieldContent,
  FieldDescription,
  FieldGroup,
  FieldLabel,
  FieldSeparator,
} from "@/components/ui/field"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { useThesisDataContext } from "@/features/thesis-editor/components/providers"
import { useThesisApi } from "@/features/thesis-editor/hooks/thesis/use-thesis-api"
import { useThesisStore } from "@/features/thesis-editor/store"
import { useToast } from "@/hooks/use-toast"
import type { ThesisSettings, ThesisSettingsUpdate } from "@/types/thesis"

const TEMPLATE_OPTIONS = ["thesis", "conference"] as const
const CSL_OPTIONS = ["ieee", "nature", "apa-numeric"] as const
const LANGUAGE_OPTIONS = ["zh-TW", "en"] as const

type SettingsFields = ThesisSettingsUpdate

const pickOption = <T extends string>(value: string, options: readonly T[], fallback: T): T =>
  options.find((option) => option === value) ?? fallback

const settingsFieldsFrom = (settings: ThesisSettings | undefined): SettingsFields => ({
  template_name: pickOption(settings?.template_name ?? "", TEMPLATE_OPTIONS, "thesis"),
  csl_style: pickOption(settings?.csl_style ?? "", CSL_OPTIONS, "ieee"),
  language: pickOption(settings?.language ?? "", LANGUAGE_OPTIONS, "zh-TW"),
})

// Output formatting (template / citation style / language). Selects persist
// immediately and silently; progress shows in the top-bar save status.
export function OutputPane() {
  const t = useTranslations("thesisEditor.panes")
  const tToasts = useTranslations("toasts")
  const { thesis } = useThesisDataContext()
  const { updateThesisSettings } = useThesisApi()
  const setSaveStatus = useThesisStore((state) => state.setSaveStatus)
  const { toast } = useToast()

  const settings = thesis?.thesis_settings

  // Local draft keyed to the settings object it was edited from: a refetch
  // (new settings identity) discards the draft — no state writes in render.
  const [draft, setDraft] = useState<{
    base: ThesisSettings | undefined
    fields: SettingsFields
  } | null>(null)
  const fields =
    draft != null && draft.base === settings ? draft.fields : settingsFieldsFrom(settings)

  // Last payload acknowledged by the API; written only from event handlers.
  const persistedRef = useRef<SettingsFields | null>(null)

  const commitField = (field: keyof SettingsFields, value: string) => {
    const next = { ...fields, [field]: value }
    setDraft({ base: settings, fields: next })

    const persist = async () => {
      if (thesis == null) return
      const baseline = persistedRef.current ?? settingsFieldsFrom(thesis.thesis_settings)
      if (JSON.stringify(next) === JSON.stringify(baseline)) return

      setSaveStatus("saving")
      const success = await updateThesisSettings(thesis.id, next)
      setSaveStatus(success ? "saved" : "error")
      if (success) {
        persistedRef.current = next
      } else {
        toast({
          title: tToasts("updateFailedTitle"),
          description: tToasts("settingsUpdateFailedDescription"),
          variant: "destructive",
        })
      }
    }
    persist().catch(() => {})
  }

  if (thesis == null) return null

  return (
    <FieldGroup>
      <Field orientation="responsive">
        <FieldContent>
          <FieldLabel htmlFor="output-template">{t("templateName")}</FieldLabel>
          <FieldDescription>{t("templateDescription")}</FieldDescription>
        </FieldContent>
        <Select
          value={fields.template_name}
          onValueChange={(value) => {
            commitField("template_name", value)
          }}
        >
          <SelectTrigger className="min-w-[180px]" id="output-template">
            <SelectValue placeholder={t("selectTemplate")} />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="thesis">{t("thesisTemplate")}</SelectItem>
            <SelectItem value="conference">{t("conferenceTemplate")}</SelectItem>
          </SelectContent>
        </Select>
      </Field>

      <FieldSeparator />

      <Field orientation="responsive">
        <FieldContent>
          <FieldLabel htmlFor="output-csl">{t("citationStyle")}</FieldLabel>
          <FieldDescription>{t("citationStyleDescription")}</FieldDescription>
        </FieldContent>
        <Select
          value={fields.csl_style}
          onValueChange={(value) => {
            commitField("csl_style", value)
          }}
        >
          <SelectTrigger className="min-w-[180px]" id="output-csl">
            <SelectValue placeholder={t("selectCitationStyle")} />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="ieee">{t("citationStyleIeee")}</SelectItem>
            <SelectItem value="nature">{t("citationStyleNature")}</SelectItem>
            <SelectItem value="apa-numeric">{t("citationStyleApaNumeric")}</SelectItem>
          </SelectContent>
        </Select>
      </Field>

      <FieldSeparator />

      <Field orientation="responsive">
        <FieldContent>
          <FieldLabel htmlFor="output-language">{t("languageLabel")}</FieldLabel>
          <FieldDescription>{t("languageDescription")}</FieldDescription>
        </FieldContent>
        <Select
          value={fields.language}
          onValueChange={(value) => {
            commitField("language", value)
          }}
        >
          <SelectTrigger className="min-w-[180px]" id="output-language">
            <SelectValue placeholder={t("selectLanguage")} />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="zh-TW">{t("languageZhTw")}</SelectItem>
            <SelectItem value="en">{t("languageEn")}</SelectItem>
          </SelectContent>
        </Select>
      </Field>
    </FieldGroup>
  )
}
