"use client"

import { Eye, EyeOff } from "lucide-react"
import { useTranslations } from "next-intl"

import { ButtonGroup } from "@/components/ui/button-group"
import { Field, FieldDescription, FieldLabel } from "@/components/ui/field"
import {
  InputGroup,
  InputGroupAddon,
  InputGroupButton,
  InputGroupInput,
} from "@/components/ui/input-group"

import { FetchModelsButton } from "./fetch-models-button"

interface ApiKeyFieldProps {
  apiKey: string
  setApiKey: (v: string) => void
  showApiKey: boolean
  toggleApiKeyVisibility: () => void
  maskedApiKey?: string
  fetchDisabled: boolean
  isListingModels: boolean
  onFetchModels: () => void
}

export const ApiKeyField = ({
  apiKey,
  setApiKey,
  showApiKey,
  toggleApiKeyVisibility,
  maskedApiKey,
  fetchDisabled,
  isListingModels,
  onFetchModels,
}: ApiKeyFieldProps) => {
  const t = useTranslations("settings.provider")
  const hasMaskedKey = maskedApiKey !== undefined && maskedApiKey !== ""

  return (
    <Field>
      <FieldLabel htmlFor="api-key">{t("apiKeyLabel")}</FieldLabel>
      <ButtonGroup className="w-full">
        <InputGroup className="h-10">
          <InputGroupInput
            id="api-key"
            placeholder={hasMaskedKey ? maskedApiKey : t("apiKeyPlaceholder")}
            type={showApiKey ? "text" : "password"}
            value={apiKey}
            onChange={(e) => setApiKey(e.target.value)}
          />
          <InputGroupAddon align="inline-end">
            <InputGroupButton
              aria-label={showApiKey ? t("hideApiKey") : t("showApiKey")}
              size="icon-xs"
              onClick={toggleApiKeyVisibility}
            >
              {showApiKey ? <EyeOff /> : <Eye />}
            </InputGroupButton>
          </InputGroupAddon>
        </InputGroup>
        <FetchModelsButton
          disabled={fetchDisabled}
          isListingModels={isListingModels}
          onFetchModels={onFetchModels}
        />
      </ButtonGroup>
      <FieldDescription>
        {hasMaskedKey && apiKey === ""
          ? t("apiKeyCurrent", { maskedKey: maskedApiKey })
          : t("apiKeyStored")}
      </FieldDescription>
    </Field>
  )
}
