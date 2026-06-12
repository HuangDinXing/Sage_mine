"use client"

import { AlertCircle, Eye, EyeOff, Loader2, RefreshCw } from "lucide-react"

import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import type { LLMProvider, ModelInfo } from "@/types/user-config"
import {
  isLLMProvider,
  PROVIDER_LABELS,
  PROVIDER_OPTIONS,
  providerRequiresApiKey,
} from "@/types/user-config"

const ApiKeyField = ({
  apiKey,
  setApiKey,
  showApiKey,
  toggleApiKeyVisibility,
  maskedApiKey,
}: {
  apiKey: string
  setApiKey: (v: string) => void
  showApiKey: boolean
  toggleApiKeyVisibility: () => void
  maskedApiKey?: string
}) => (
  <div className="space-y-2">
    <Label htmlFor="api-key">API Key</Label>
    <div className="relative">
      <Input
        className="pr-10"
        id="api-key"
        placeholder={maskedApiKey === undefined || maskedApiKey === "" ? "Enter your API key" : maskedApiKey}
        type={showApiKey ? "text" : "password"}
        value={apiKey}
        onChange={e => setApiKey(e.target.value)}
      />
      <Button
        className="absolute right-0 top-0 h-full px-3"
        size="icon"
        type="button"
        variant="ghost"
        onClick={toggleApiKeyVisibility}
      >
        {showApiKey ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
      </Button>
    </div>
    {maskedApiKey && !apiKey ? (
      <p className="text-xs text-muted-foreground">
        Current key: {maskedApiKey} (enter new key to update)
      </p>
    ) : (
      <p className="text-xs text-muted-foreground">
        Your API key will be securely stored and encrypted
      </p>
    )}
  </div>
)

const EndpointField = ({
  endpoint,
  setEndpoint,
}: {
  endpoint: string
  setEndpoint: (v: string) => void
}) => (
  <div className="space-y-2">
    <Label htmlFor="endpoint">Endpoint</Label>
    <Input
      id="endpoint"
      placeholder="http://localhost:11434"
      value={endpoint}
      onChange={e => setEndpoint(e.target.value)}
    />
    <p className="text-xs text-muted-foreground">Enter your Ollama server endpoint</p>
  </div>
)

const ModelSelect = ({
  label,
  description,
  placeholder,
  value,
  onChange,
  models,
}: {
  label: string
  description: string
  placeholder: string
  value: string
  onChange: (v: string) => void
  models: ModelInfo[]
}) => (
  <div className="space-y-2">
    <Label>{label}</Label>
    <p className="text-xs text-muted-foreground">{description}</p>
    <Select value={value} onValueChange={onChange}>
      <SelectTrigger className="w-full">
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
  </div>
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

  return (
    <div className="space-y-4">
      <div className="space-y-2">
        <Label>Provider</Label>
        <Select
          value={provider}
          onValueChange={v => {
            if (isLLMProvider(v)) {
              setProvider(v)
            }
          }}
        >
          <SelectTrigger className="w-full">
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
      </div>

      {requiresApiKey ? (
        <ApiKeyField
          apiKey={apiKey}
          maskedApiKey={maskedApiKey}
          setApiKey={setApiKey}
          showApiKey={showApiKey}
          toggleApiKeyVisibility={toggleApiKeyVisibility}
        />
      ) : (
        <EndpointField endpoint={endpoint} setEndpoint={setEndpoint} />
      )}

      <Button
        className="w-full"
        disabled={isListingModels || (requiresApiKey ? !apiKey && !hasExistingConfig : !endpoint)}
        type="button"
        variant="outline"
        onClick={onFetchModels}
      >
        {isListingModels ? (
          <>
            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            Fetching Models...
          </>
        ) : (
          <>
            <RefreshCw className="mr-2 h-4 w-4" />
            Fetch Available Models
          </>
        )}
      </Button>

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
          <ModelSelect
            description="Used for agent conversations, rule review, and full-text extraction"
            label="Large Model"
            models={models}
            placeholder="Select a large model"
            value={chatModelLarge}
            onChange={setChatModelLarge}
          />
          <ModelSelect
            description="Used for section classification, metadata/references extraction, and image analysis"
            label="Small Model"
            models={models}
            placeholder="Select a small model"
            value={chatModelSmall}
            onChange={setChatModelSmall}
          />
        </>
      ) : null}
    </div>
  )
}
