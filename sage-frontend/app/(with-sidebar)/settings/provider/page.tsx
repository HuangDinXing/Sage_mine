"use client"

import { useCallback, useEffect, useState } from "react"

import { Bot, Loader2, Save } from "lucide-react"

import { ProviderSection } from "@/components/settings/provider-section"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
import { buildConfigUpdate, useUserConfig } from "@/hooks/use-user-config"
import type {
  ListModelsRequest,
  ModelInfo,
  ProviderConfig,
  UserConfigResponse,
  UserConfigUpdate,
} from "@/types/user-config"
import { LLMProvider, providerRequiresApiKey } from "@/types/user-config"

const pickModel = (preferred: string, saved: string | undefined, models: ModelInfo[]) => {
  const target = preferred || saved
  return target && models.some(m => m.name === target) ? target : models[0].name
}

const buildProviderConfig = ({
  provider,
  apiKey,
  endpoint,
  chatModelLarge,
  chatModelSmall,
}: {
  provider: LLMProvider
  apiKey: string
  endpoint: string
  chatModelLarge: string
  chatModelSmall: string
}): ProviderConfig =>
  provider === LLMProvider.OLLAMA
    ? {
        provider,
        endpoint,
        chat_model_large: chatModelLarge,
        chat_model_small: chatModelSmall,
      }
    : {
        provider,
        api_key: apiKey,
        chat_model_large: chatModelLarge,
        chat_model_small: chatModelSmall,
      }

const getInitialFormState = (existingConfig: ProviderConfig | null | undefined) => ({
  provider: existingConfig?.provider ?? LLMProvider.OPENAI,
  endpoint: existingConfig && "endpoint" in existingConfig ? existingConfig.endpoint : "",
  chatModelLarge: existingConfig?.chat_model_large ?? "",
  chatModelSmall: existingConfig?.chat_model_small ?? "",
  maskedApiKey:
    existingConfig && "api_key" in existingConfig ? existingConfig.api_key : undefined,
})

// This page must stay savable for new users whose provider_config is still
// null, so it builds the full payload itself instead of relying on
// buildConfigUpdate's null-guard.
const buildProviderUpdate = (
  userConfig: UserConfigResponse,
  providerConfig: ProviderConfig
): UserConfigUpdate =>
  buildConfigUpdate(userConfig, { provider_config: providerConfig }) ?? {
    language: userConfig.language,
    conversion_mode: userConfig.conversion_mode,
    custom_rules: userConfig.custom_rules ?? [],
    provider_config: providerConfig,
  }

const ProviderSettingsForm = ({
  userConfig,
  updateUserConfig,
  isUpdating,
  listModels,
  isListingModels,
  listModelsError,
  resetListModelsError,
}: {
  userConfig: UserConfigResponse
  updateUserConfig: (update: UserConfigUpdate) => Promise<UserConfigResponse>
  isUpdating: boolean
  listModels: (request: ListModelsRequest) => Promise<ModelInfo[]>
  isListingModels: boolean
  listModelsError: Error | null
  resetListModelsError: () => void
}) => {
  const existingConfig = userConfig.provider_config
  const initialState = getInitialFormState(existingConfig)
  const { maskedApiKey } = initialState

  const [provider, setProvider] = useState<LLMProvider>(initialState.provider)
  const [apiKey, setApiKey] = useState("")
  const [endpoint, setEndpoint] = useState(initialState.endpoint)
  const [showApiKey, setShowApiKey] = useState(false)
  const [chatModelLarge, setChatModelLarge] = useState(initialState.chatModelLarge)
  const [chatModelSmall, setChatModelSmall] = useState(initialState.chatModelSmall)
  const [models, setModels] = useState<ModelInfo[]>([])

  // Reset models when provider changes
  const handleProviderChange = (newProvider: LLMProvider) => {
    if (newProvider !== provider) {
      setProvider(newProvider)
      setModels([])
      setChatModelLarge("")
      setChatModelSmall("")
      setApiKey("")
      setEndpoint("")
      resetListModelsError()
    }
  }

  const handleFetchModels = useCallback(async () => {
    resetListModelsError()

    const requiresApiKey = providerRequiresApiKey(provider)

    try {
      const result = await listModels({
        provider,
        ...(requiresApiKey && apiKey ? { api_key: apiKey } : {}),
        ...(!requiresApiKey && endpoint ? { endpoint } : {}),
      })

      setModels(result)

      if (result.length > 0) {
        const saved = existingConfig?.provider === provider ? existingConfig : undefined
        setChatModelLarge(pickModel(chatModelLarge, saved?.chat_model_large, result))
        setChatModelSmall(pickModel(chatModelSmall, saved?.chat_model_small, result))
      }
    } catch {
      // Error is handled by mutation
    }
  }, [
    provider,
    apiKey,
    endpoint,
    chatModelLarge,
    chatModelSmall,
    listModels,
    resetListModelsError,
    existingConfig,
  ])

  // Auto-fetch models when the saved provider is selected and models are
  // empty — covers both initial mount and switching back to the saved provider
  useEffect(() => {
    if (provider === existingConfig?.provider && models.length === 0 && !isListingModels) {
      handleFetchModels()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [existingConfig, provider])

  const handleSave = async () => {
    const providerConfig = buildProviderConfig({
      provider,
      apiKey: apiKey || (maskedApiKey ?? ""),
      endpoint,
      chatModelLarge,
      chatModelSmall,
    })

    await updateUserConfig(buildProviderUpdate(userConfig, providerConfig))
  }

  const toggleApiKeyVisibility = () => {
    setShowApiKey(!showApiKey)
  }

  const isProcessing = isUpdating || isListingModels
  const hasModels = models.length > 0
  const canSave = hasModels && chatModelLarge && chatModelSmall

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>LLM Provider</CardTitle>
          <CardDescription>Configure your AI model provider</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <ProviderSection
            apiKey={apiKey}
            chatModelLarge={chatModelLarge}
            chatModelSmall={chatModelSmall}
            endpoint={endpoint}
            hasExistingConfig={Boolean(existingConfig)}
            isListingModels={isListingModels}
            listModelsError={listModelsError}
            maskedApiKey={maskedApiKey}
            models={models}
            provider={provider}
            setApiKey={setApiKey}
            setChatModelLarge={setChatModelLarge}
            setChatModelSmall={setChatModelSmall}
            setEndpoint={setEndpoint}
            setProvider={handleProviderChange}
            showApiKey={showApiKey}
            toggleApiKeyVisibility={toggleApiKeyVisibility}
            onFetchModels={handleFetchModels}
          />
        </CardContent>
      </Card>

      <Button className="w-full" disabled={isProcessing || !canSave} onClick={handleSave}>
        {isUpdating ? (
          <>
            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            Saving...
          </>
        ) : (
          <>
            <Save className="mr-2 h-4 w-4" />
            Save Configuration
          </>
        )}
      </Button>
    </div>
  )
}

export default function ProviderSettingsPage() {
  const {
    userConfig,
    isLoading,
    updateUserConfig,
    isUpdatingUserConfig,
    listModels,
    isListingModels,
    listModelsError,
    resetListModelsError,
  } = useUserConfig()

  return (
    <div className="container mx-auto max-w-2xl p-6">
      <div className="mb-6">
        <div className="flex items-center gap-2 text-lg font-semibold">
          <Bot className="h-5 w-5" />
          <span>LLM Provider</span>
        </div>
        <p className="text-sm text-muted-foreground">Configure your AI model provider</p>
      </div>

      {isLoading || !userConfig ? (
        <div className="space-y-4">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-32" />
        </div>
      ) : (
        <ProviderSettingsForm
          isListingModels={isListingModels}
          isUpdating={isUpdatingUserConfig}
          listModels={listModels}
          listModelsError={listModelsError}
          resetListModelsError={resetListModelsError}
          updateUserConfig={updateUserConfig}
          userConfig={userConfig}
        />
      )}
    </div>
  )
}
