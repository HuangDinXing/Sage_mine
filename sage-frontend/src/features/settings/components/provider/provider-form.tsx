"use client"

import { AlertCircle } from "lucide-react"
import { useTranslations } from "next-intl"

import { Alert, AlertDescription } from "@/components/ui/alert"
import {
  Field,
  FieldContent,
  FieldDescription,
  FieldGroup,
  FieldLabel,
  FieldLegend,
  FieldSeparator,
  FieldSet,
} from "@/components/ui/field"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import type { LLMProvider, ModelInfo } from "@/features/settings/types/user-config"
import {
  isLLMProvider,
  PROVIDER_LABELS,
  PROVIDER_OPTIONS,
  providerRequiresApiKey,
} from "@/features/settings/types/user-config"

import { ApiKeyField } from "./api-key-field"
import { EndpointField } from "./endpoint-field"
import { ModelSelect } from "./model-select"

// Object.entries avoids a dynamic PROVIDER_LABELS[p] lookup (object-injection).
const providerLabels = new Map<string, string>(Object.entries(PROVIDER_LABELS))

interface ProviderFormProps {
  provider: LLMProvider
  setProvider: (p: LLMProvider) => void
  apiKey: string
  setApiKey: (v: string) => void
  endpoint: string
  setEndpoint: (v: string) => void
  chatModelLarge: string
  setChatModelLarge: (v: string) => void
  chatModelSmall: string
  setChatModelSmall: (v: string) => void
  models: ModelInfo[]
  noSupportedModels: boolean
  isListingModels: boolean
  listModelsError: Error | null
  onFetchModels: () => void
  showApiKey: boolean
  toggleApiKeyVisibility: () => void
  maskedApiKey?: string
  hasExistingConfig: boolean
}

export function ProviderForm({
  provider,
  setProvider,
  apiKey,
  setApiKey,
  endpoint,
  setEndpoint,
  chatModelLarge,
  setChatModelLarge,
  chatModelSmall,
  setChatModelSmall,
  models,
  noSupportedModels,
  isListingModels,
  listModelsError,
  onFetchModels,
  showApiKey,
  toggleApiKeyVisibility,
  maskedApiKey,
  hasExistingConfig,
}: ProviderFormProps) {
  const t = useTranslations("settings.provider")
  const requiresApiKey = providerRequiresApiKey(provider)
  const hasModels = models.length > 0
  const fetchDisabled =
    isListingModels || (requiresApiKey ? apiKey === "" && !hasExistingConfig : endpoint === "")

  return (
    <FieldGroup>
      <Field orientation="responsive">
        <FieldContent>
          <FieldLabel htmlFor="provider-select">{t("providerLabel")}</FieldLabel>
          <FieldDescription>{t("providerDescription")}</FieldDescription>
        </FieldContent>
        <Select
          value={provider}
          onValueChange={(v) => {
            if (isLLMProvider(v)) {
              setProvider(v)
            }
          }}
        >
          <SelectTrigger className="min-w-[180px]" id="provider-select">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {PROVIDER_OPTIONS.map((p) => (
              <SelectItem key={p} value={p}>
                {providerLabels.get(p) ?? p}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </Field>

      {requiresApiKey ? (
        <ApiKeyField
          apiKey={apiKey}
          fetchDisabled={fetchDisabled}
          isListingModels={isListingModels}
          maskedApiKey={maskedApiKey}
          setApiKey={setApiKey}
          showApiKey={showApiKey}
          toggleApiKeyVisibility={toggleApiKeyVisibility}
          onFetchModels={onFetchModels}
        />
      ) : (
        <EndpointField
          endpoint={endpoint}
          fetchDisabled={fetchDisabled}
          isListingModels={isListingModels}
          setEndpoint={setEndpoint}
          onFetchModels={onFetchModels}
        />
      )}

      {listModelsError !== null ? (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>
            {requiresApiKey ? t("fetchModelsErrorApiKey") : t("fetchModelsErrorEndpoint")}
          </AlertDescription>
        </Alert>
      ) : null}

      {noSupportedModels ? (
        <Alert>
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>{t("noSupportedModels")}</AlertDescription>
        </Alert>
      ) : null}

      {hasModels ? (
        <>
          <FieldSeparator />
          <FieldSet>
            <FieldLegend variant="label">{t("modelsLegend")}</FieldLegend>
            <FieldDescription>{t("modelsDescription")}</FieldDescription>
            <div className="grid gap-6 md:grid-cols-2">
              <ModelSelect
                description={t("largeModelDescription")}
                id="chat-model-large"
                label={t("largeModelLabel")}
                models={models}
                placeholder={t("largeModelPlaceholder")}
                value={chatModelLarge}
                onChange={setChatModelLarge}
              />
              <ModelSelect
                description={t("smallModelDescription")}
                id="chat-model-small"
                label={t("smallModelLabel")}
                models={models}
                placeholder={t("smallModelPlaceholder")}
                value={chatModelSmall}
                onChange={setChatModelSmall}
              />
            </div>
          </FieldSet>
        </>
      ) : null}
    </FieldGroup>
  )
}
