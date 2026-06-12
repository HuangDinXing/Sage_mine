"use client"

import { Label } from "@/components/ui/label"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import type { ConversionMode } from "@/types/user-config"
import {
  CONVERSION_MODE_LABELS,
  CONVERSION_MODE_OPTIONS,
  isConversionMode,
} from "@/types/user-config"

export const ConversionModeSection = ({
  conversionMode,
  setConversionMode,
}: {
  conversionMode: ConversionMode
  setConversionMode: (m: ConversionMode) => void
}) => (
  <div className="space-y-2">
    <Label htmlFor="conversion-mode-select">File Conversion Mode</Label>
    <Select
      value={conversionMode}
      onValueChange={v => {
        if (isConversionMode(v)) {
          setConversionMode(v)
        }
      }}
    >
      <SelectTrigger className="w-full" id="conversion-mode-select">
        <SelectValue />
      </SelectTrigger>
      <SelectContent>
        {CONVERSION_MODE_OPTIONS.map(key => (
          <SelectItem key={key} value={key}>
            {CONVERSION_MODE_LABELS[key as ConversionMode]}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
    <p className="text-sm text-muted-foreground">
      Select the backend used to convert PDF files (DOCX always uses Docling)
    </p>
  </div>
)
