"use client"

import { AlertCircle, Eye, EyeOff, RefreshCw } from "lucide-react"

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
import type { LLMProvider, ModelInfo } from "@/types/user-config"
import {
  isLLMProvider,
  PROVIDER_LABELS,
  PROVIDER_OPTIONS,
  providerRequiresApiKey,
} from "@/types/user-config"

const FetchModelsButton = ({
  disabled,
  isListingModels,
  onFetchModels,
}: {
  disabled: boolean
  isListingModels: boolean
  onFetchModels: () => void
}) => (
  <Button disabled={disabled} type="button" variant="outline" onClick={onFetchModels}>
    {isListingModels ? <Spinner /> : <RefreshCw />}
    {isListingModels ? "Fetching..." : "Fetch Models"}
  </Button>
)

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
}) => (
  <Field>
    <FieldLabel htmlFor="api-key">API Key</FieldLabel>
    <ButtonGroup className="w-full">
      <InputGroup className="h-10">
        <InputGroupInput
          id="api-key"
          type={showApiKey ? "text" : "password"}
          value={apiKey}
          placeholder={
            maskedApiKey === undefined || maskedApiKey === "" ? "Enter your API key" : maskedApiKey
          }
          onChange={e => setApiKey(e.target.value)}
        />
        <InputGroupAddon align="inline-end">
          <InputGroupButton
            aria-label={showApiKey ? "Hide API key" : "Show API key"}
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
        ? `Current key: ${maskedApiKey} (enter a new key to update)`
        : "Your API key is stored encrypted"}
    </FieldDescription>
  </Field>
)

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
}) => (
  <Field>
    <FieldLabel htmlFor="endpoint">Endpoint</FieldLabel>
    <ButtonGroup className="w-full">
      <InputGroup className="h-10">
        <InputGroupInput
          id="endpoint"
          placeholder="http://localhost:11434"
          value={endpoint}
          onChange={e => setEndpoint(e.target.value)}
        />
      </InputGroup>
      <FetchModelsButton
        disabled={fetchDisabled}
        isListingModels={isListingModels}
        onFetchModels={onFetchModels}
      />
    </ButtonGroup>
    <FieldDescription>Your Ollama server endpoint</FieldDescription>
  </Field>
)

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
        {models.map(m => (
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
  const requiresApiKey = providerRequiresApiKey(provider)
  const hasModels = models.length > 0
  const fetchDisabled =
    isListingModels || (requiresApiKey ? !apiKey && !hasExistingConfig : !endpoint)

  return (
    <FieldGroup>
      <Field orientation="responsive">
        <FieldContent>
          <FieldLabel htmlFor="provider-select">Provider</FieldLabel>
          <FieldDescription>The LLM service that powers the AI agent</FieldDescription>
        </FieldContent>
        <Select
          value={provider}
          onValueChange={v => {
            if (isLLMProvider(v)) {
              setProvider(v)
            }
          }}
        >
          <SelectTrigger className="min-w-[180px]" id="provider-select">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {PROVIDER_OPTIONS.map(p => (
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
            Failed to fetch models. Please check your {requiresApiKey ? "API key" : "endpoint"} and
            try again.
          </AlertDescription>
        </Alert>
      ) : null}

      {hasModels ? (
        <>
          <FieldSeparator />
          <FieldSet>
            <FieldLegend variant="label">Models</FieldLegend>
            <FieldDescription>
              Choose which of the fetched models to use for each kind of task
            </FieldDescription>
            <div className="grid gap-6 md:grid-cols-2">
              <ModelSelect
                description="Agent conversations, rule review, and full-text extraction"
                id="chat-model-large"
                label="Large Model"
                models={models}
                placeholder="Select a large model"
                value={chatModelLarge}
                onChange={setChatModelLarge}
              />
              <ModelSelect
                description="Section classification, metadata/references extraction, and image analysis"
                id="chat-model-small"
                label="Small Model"
                models={models}
                placeholder="Select a small model"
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
