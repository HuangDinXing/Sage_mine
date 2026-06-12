"use client"

import { useForm } from "react-hook-form"

import { Form, FormControl, FormDescription, FormItem, FormLabel } from "@/components/ui/form"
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

export function ConversionModeSection({
  conversionMode,
  setConversionMode,
}: {
  conversionMode: ConversionMode
  setConversionMode: (m: ConversionMode) => void
}) {
  const form = useForm()

  return (
    <Form {...form}>
      <div className="space-y-4">
        <FormItem>
          <FormLabel>File Conversion Mode</FormLabel>
          <FormControl>
            <Select
              value={conversionMode}
              onValueChange={v => {
                if (isConversionMode(v)) {
                  setConversionMode(v)
                }
              }}
            >
              <SelectTrigger className="w-full">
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
          </FormControl>
          <FormDescription>
            Select the backend used to convert PDF files (DOCX always uses Docling)
          </FormDescription>
        </FormItem>
      </div>
    </Form>
  )
}
