"use client"

import { Field, FieldDescription, FieldLabel } from "@/components/ui/field"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import type { ModelInfo } from "@/features/settings/types/user-config"

interface ModelSelectProps {
  id: string
  label: string
  description: string
  placeholder: string
  value: string
  onChange: (v: string) => void
  models: ModelInfo[]
}

export const ModelSelect = ({
  id,
  label,
  description,
  placeholder,
  value,
  onChange,
  models,
}: ModelSelectProps) => (
  <Field>
    <FieldLabel htmlFor={id}>{label}</FieldLabel>
    <Select value={value} onValueChange={onChange}>
      <SelectTrigger id={id}>
        <SelectValue placeholder={placeholder} />
      </SelectTrigger>
      <SelectContent>
        {models.map((m) => (
          <SelectItem key={m.name} value={m.name}>
            {m.name}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
    <FieldDescription>{description}</FieldDescription>
  </Field>
)
