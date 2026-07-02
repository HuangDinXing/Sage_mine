"use client"

import { useTranslations } from "next-intl"

import {
  Field,
  FieldContent,
  FieldDescription,
  FieldLabel,
  FieldLegend,
  FieldSet,
  FieldTitle,
} from "@/components/ui/field"
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group"
import {
  ConversionMode,
  CONVERSION_MODE_LABELS,
  CONVERSION_MODE_OPTIONS,
  isConversionMode,
} from "@/features/settings/types/user-config"

// Maps avoid dynamic record indexing (object-injection) when rendering options.
const CONVERSION_MODE_DESCRIPTION_KEYS = new Map<ConversionMode, string>([
  [ConversionMode.DOCLING, "conversionModeDoclingDescription"],
  [ConversionMode.MARKER, "conversionModeMarkerDescription"],
  [ConversionMode.MINERU_PIPELINE, "conversionModeMineruPipelineDescription"],
  [ConversionMode.MINERU_VLM, "conversionModeMineruVlmDescription"],
  [ConversionMode.MINERU_VLM_HIGH, "conversionModeMineruVlmHighDescription"],
])

const CONVERSION_MODE_LABEL_MAP = new Map<string, string>(Object.entries(CONVERSION_MODE_LABELS))

// Choice cards (selectable bordered fields) following the shadcn field docs.
export const ConversionModeField = ({
  conversionMode,
  setConversionMode,
}: {
  conversionMode: ConversionMode
  setConversionMode: (m: ConversionMode) => void
}) => {
  const t = useTranslations("settings.general")

  return (
    <FieldSet>
      <FieldLegend variant="label">{t("conversionModeLegend")}</FieldLegend>
      <FieldDescription>{t("conversionModeDescription")}</FieldDescription>
      <RadioGroup
        value={conversionMode}
        onValueChange={(v) => {
          if (isConversionMode(v)) {
            setConversionMode(v)
          }
        }}
      >
        {CONVERSION_MODE_OPTIONS.map((mode) => (
          <FieldLabel key={mode} htmlFor={`conversion-mode-${mode}`}>
            <Field orientation="horizontal">
              <FieldContent>
                <FieldTitle>{CONVERSION_MODE_LABEL_MAP.get(mode) ?? mode}</FieldTitle>
                <FieldDescription>
                  {t(CONVERSION_MODE_DESCRIPTION_KEYS.get(mode) ?? "")}
                </FieldDescription>
              </FieldContent>
              <RadioGroupItem id={`conversion-mode-${mode}`} value={mode} />
            </Field>
          </FieldLabel>
        ))}
      </RadioGroup>
    </FieldSet>
  )
}
