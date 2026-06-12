"use client"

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
import type { ConversionMode } from "@/types/user-config"
import {
  CONVERSION_MODE_LABELS,
  CONVERSION_MODE_OPTIONS,
  isConversionMode,
} from "@/types/user-config"

const CONVERSION_MODE_DESCRIPTIONS: Record<ConversionMode, string> = {
  docling: "Default backend for PDF conversion. DOCX files always use Docling.",
  marker: "Alternative PDF backend optimized for academic papers.",
}

// Choice cards (selectable bordered fields) following the shadcn field docs.
export const ConversionModeSection = ({
  conversionMode,
  setConversionMode,
}: {
  conversionMode: ConversionMode
  setConversionMode: (m: ConversionMode) => void
}) => (
  <FieldSet>
    <FieldLegend variant="label">File Conversion Mode</FieldLegend>
    <FieldDescription>Select the backend used to convert PDF files</FieldDescription>
    <RadioGroup
      value={conversionMode}
      onValueChange={v => {
        if (isConversionMode(v)) {
          setConversionMode(v)
        }
      }}
    >
      {CONVERSION_MODE_OPTIONS.map(mode => (
        <FieldLabel key={mode} htmlFor={`conversion-mode-${mode}`}>
          <Field orientation="horizontal">
            <FieldContent>
              <FieldTitle>{CONVERSION_MODE_LABELS[mode]}</FieldTitle>
              <FieldDescription>{CONVERSION_MODE_DESCRIPTIONS[mode]}</FieldDescription>
            </FieldContent>
            <RadioGroupItem id={`conversion-mode-${mode}`} value={mode} />
          </Field>
        </FieldLabel>
      ))}
    </RadioGroup>
  </FieldSet>
)
