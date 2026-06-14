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
import type { ConversionMode } from "@/features/settings/types/user-config"
import {
  CONVERSION_MODE_LABELS,
  CONVERSION_MODE_OPTIONS,
  isConversionMode,
} from "@/features/settings/types/user-config"

const CONVERSION_MODE_DESCRIPTION_KEYS: Record<ConversionMode, string> = {
  docling: "conversionModeDoclingDescription",
  marker: "conversionModeMarkerDescription",
}

// Choice cards (selectable bordered fields) following the shadcn field docs.
export const ConversionModeSection = ({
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
                <FieldTitle>{CONVERSION_MODE_LABELS[mode]}</FieldTitle>
                <FieldDescription>{t(CONVERSION_MODE_DESCRIPTION_KEYS[mode])}</FieldDescription>
              </FieldContent>
              <RadioGroupItem id={`conversion-mode-${mode}`} value={mode} />
            </Field>
          </FieldLabel>
        ))}
      </RadioGroup>
    </FieldSet>
  )
}
