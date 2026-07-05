"use client"

import { Brain } from "lucide-react"
import { useTranslations } from "next-intl"

import { Badge } from "@/components/ui/badge"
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
}: ModelSelectProps) => {
  const t = useTranslations("settings.provider")

  return (
    <Field>
      <FieldLabel htmlFor={id}>{label}</FieldLabel>
      <Select value={value} onValueChange={onChange}>
        <SelectTrigger id={id}>
          <SelectValue placeholder={placeholder} />
        </SelectTrigger>
        <SelectContent>
          {/* Every listed model already passed the vision/tools capability
              filter, so only reasoning support is worth calling out. */}
          {models.map((m) => (
            <SelectItem key={m.name} value={m.name}>
              <span className="flex items-center gap-2">
                {m.name}
                {m.capabilities?.supports_reasoning === true ? (
                  <Badge variant="outline">
                    <Brain className="h-3 w-3" />
                    {t("reasoningBadge")}
                  </Badge>
                ) : null}
              </span>
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      <FieldDescription>{description}</FieldDescription>
    </Field>
  )
}
