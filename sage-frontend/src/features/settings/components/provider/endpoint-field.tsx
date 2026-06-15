"use client"

import { useTranslations } from "next-intl"

import { ButtonGroup } from "@/components/ui/button-group"
import { Field, FieldDescription, FieldLabel } from "@/components/ui/field"
import { InputGroup, InputGroupInput } from "@/components/ui/input-group"

import { FetchModelsButton } from "./fetch-models-button"

interface EndpointFieldProps {
  endpoint: string
  setEndpoint: (v: string) => void
  fetchDisabled: boolean
  isListingModels: boolean
  onFetchModels: () => void
}

export const EndpointField = ({
  endpoint,
  setEndpoint,
  fetchDisabled,
  isListingModels,
  onFetchModels,
}: EndpointFieldProps) => {
  const t = useTranslations("settings.provider")

  return (
    <Field>
      <FieldLabel htmlFor="endpoint">{t("endpointLabel")}</FieldLabel>
      <ButtonGroup className="w-full">
        <InputGroup className="h-10">
          <InputGroupInput
            id="endpoint"
            placeholder="http://localhost:11434"
            value={endpoint}
            onChange={(e) => setEndpoint(e.target.value)}
          />
        </InputGroup>
        <FetchModelsButton
          disabled={fetchDisabled}
          isListingModels={isListingModels}
          onFetchModels={onFetchModels}
        />
      </ButtonGroup>
      <FieldDescription>{t("endpointDescription")}</FieldDescription>
    </Field>
  )
}
