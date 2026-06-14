"use client"

import { AlertCircle, Eye, EyeOff, RefreshCw } from "lucide-react"
import { useTranslations } from "next-intl"

import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { ButtonGroup } from "@/components/ui/button-group"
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
  InputGroup,
  InputGroupAddon,
  InputGroupButton,
  InputGroupInput,
} from "@/components/ui/input-group"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Spinner } from "@/components/ui/spinner"
import type { LLMProvider, ModelInfo } from "@/features/settings/types/user-config"
import {
  isLLMProvider,
  PROVIDER_LABELS,
  PROVIDER_OPTIONS,
  providerRequiresApiKey,
} from "@/features/settings/types/user-config"

const FetchModelsButton = ({
  disabled,
  isListingModels,
  onFetchModels,
}: {
  disabled: boolean
  isListingModels: boolean
  onFetchModels: () => void
}) => {
  const t = useTranslations("settings.provider")

  return (
    <Button disabled={disabled} type="button" variant="outline" onClick={onFetchModels}>
      {isListingModels ? <Spinner /> : <RefreshCw />}
      {isListingModels ? t("fetching") : t("fetchModels")}
    </Button>
  )
}

const ApiKeyField = ({
  apiKey,
  setApiKey,
  showApiKey,
  toggleApiKeyVisibility,
  maskedApiKey,
  fetchDisabled,
  isListingModels,
  onFetchModels,
}: {
  apiKey: string
  setApiKey: (v: string) => void
  showApiKey: boolean
  toggleApiKeyVisibility: () => void
  maskedApiKey?: string
  fetchDisabled: boolean
  isListingModels: boolean
  onFetchModels: () => void
}) => {
  const t = useTranslations("settings.provider")

  return (
    <Field>
      <FieldLabel htmlFor="api-key">{t("apiKeyLabel")}</FieldLabel>
      <ButtonGroup className="w-full">
        <InputGroup className="h-10">
          <InputGroupInput
            id="api-key"
            type={showApiKey ? "text" : "password"}
            value={apiKey}
            placeholder={
              maskedApiKey === undefined || maskedApiKey === ""
                ? t("apiKeyPlaceholder")
                : maskedApiKey
            }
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
        {maskedApiKey && !apiKey
          ? t("apiKeyCurrent", { maskedKey: maskedApiKey })
          : t("apiKeyStored")}
      </FieldDescription>
    </Field>
  )
}

const EndpointField = ({
  endpoint,
  setEndpoint,
  fetchDisabled,
  isListingModels,
  onFetchModels,
}: {
  endpoint: string
  setEndpoint: (v: string) => void
  fetchDisabled: boolean
  isListingModels: boolean
  onFetchModels: () => void
}) => {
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

const ModelSelect = ({
  id,
  label,
  description,
  placeholder,
  value,
  onChange,
  models,
}: {
  id: string
  label: string
  description: string
  placeholder: string
  value: string
  onChange: (v: string) => void
  models: ModelInfo[]
}) => (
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

export function ProviderSection({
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
  isListingModels,
  listModelsError,
  onFetchModels,
  showApiKey,
  toggleApiKeyVisibility,
  maskedApiKey,
  hasExistingConfig,
}: {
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
  isListingModels: boolean
  listModelsError: Error | null
  onFetchModels: () => void
  showApiKey: boolean
  toggleApiKeyVisibility: () => void
  maskedApiKey?: string
  hasExistingConfig: boolean
}) {
  const t = useTranslations("settings.provider")
  const requiresApiKey = providerRequiresApiKey(provider)
  const hasModels = models.length > 0
  const fetchDisabled =
    isListingModels || (requiresApiKey ? !apiKey && !hasExistingConfig : !endpoint)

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
                {PROVIDER_LABELS[p]}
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

      {listModelsError ? (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>
            {requiresApiKey ? t("fetchModelsErrorApiKey") : t("fetchModelsErrorEndpoint")}
          </AlertDescription>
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
