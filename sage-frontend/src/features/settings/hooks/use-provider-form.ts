"use client"

import { useCallback, useEffect, useState } from "react"

import { useUnsavedChangesGuard } from "@/components/layout/unsaved-changes-guard"
import { filterSupportedModels } from "@/features/settings/lib/model-capabilities"
import {
  buildListModelsRequest,
  buildProviderConfig,
  buildProviderUpdate,
  getInitialProviderFormState,
  pickModel,
} from "@/features/settings/lib/provider-config"
import type {
  ListModelsRequest,
  LLMProvider,
  ModelInfo,
  UserConfigResponse,
  UserConfigUpdate,
} from "@/features/settings/types/user-config"

interface UseProviderFormOptions {
  userConfig: UserConfigResponse
  updateUserConfig: (update: UserConfigUpdate) => Promise<UserConfigResponse>
  listModels: (request: ListModelsRequest) => Promise<ModelInfo[]>
  isListingModels: boolean
  resetListModelsError: () => void
}

// State machine for the provider settings form: provider selection, API key /
// endpoint entry, model fetching, and the save payload. Pure builders live in
// lib/provider-config.
export function useProviderForm({
  userConfig,
  updateUserConfig,
  listModels,
  isListingModels,
  resetListModelsError,
}: UseProviderFormOptions) {
  const existingConfig = userConfig.provider_config
  const initialState = getInitialProviderFormState(existingConfig)
  const { maskedApiKey } = initialState

  const [provider, setProvider] = useState<LLMProvider>(initialState.provider)
  const [apiKey, setApiKey] = useState("")
  const [endpoint, setEndpoint] = useState(initialState.endpoint)
  const [showApiKey, setShowApiKey] = useState(false)
  const [chatModelLarge, setChatModelLarge] = useState(initialState.chatModelLarge)
  const [chatModelSmall, setChatModelSmall] = useState(initialState.chatModelSmall)
  const [models, setModels] = useState<ModelInfo[]>([])
  // Provider returned models but none passed the capability filter.
  const [noSupportedModels, setNoSupportedModels] = useState(false)

  // Reset dependent fields when the provider changes.
  const handleProviderChange = (newProvider: LLMProvider) => {
    if (newProvider !== provider) {
      setProvider(newProvider)
      setModels([])
      setNoSupportedModels(false)
      setChatModelLarge("")
      setChatModelSmall("")
      setApiKey("")
      setEndpoint("")
      resetListModelsError()
    }
  }

  const handleFetchModels = useCallback(async () => {
    resetListModelsError()

    try {
      const result = await listModels(buildListModelsRequest(provider, apiKey, endpoint))
      const supported = filterSupportedModels(result)

      setModels(supported)
      setNoSupportedModels(result.length > 0 && supported.length === 0)

      if (supported.length > 0) {
        const saved = existingConfig?.provider === provider ? existingConfig : undefined
        // pickModel also re-homes a previously saved model that the
        // capability filter no longer allows.
        setChatModelLarge(pickModel(chatModelLarge, saved?.chat_model_large, supported))
        setChatModelSmall(pickModel(chatModelSmall, saved?.chat_model_small, supported))
      }
    } catch {
      // Error is surfaced through the listModels mutation state.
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

  // Auto-fetch models when the saved provider is selected and models are empty —
  // covers both initial mount and switching back to the saved provider.
  useEffect(() => {
    if (provider === existingConfig?.provider && models.length === 0 && !isListingModels) {
      handleFetchModels().catch(() => undefined)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [existingConfig, provider])

  const handleSave = async () => {
    const providerConfig = buildProviderConfig({
      provider,
      apiKey: apiKey !== "" ? apiKey : (maskedApiKey ?? ""),
      endpoint,
      chatModelLarge,
      chatModelSmall,
    })

    await updateUserConfig(buildProviderUpdate(userConfig, providerConfig))
    setApiKey("")
  }

  const toggleApiKeyVisibility = () => {
    setShowApiKey((prev) => !prev)
  }

  const canSave = models.length > 0 && chatModelLarge !== "" && chatModelSmall !== ""
  const isDirty =
    apiKey !== "" ||
    provider !== initialState.provider ||
    endpoint !== initialState.endpoint ||
    chatModelLarge !== initialState.chatModelLarge ||
    chatModelSmall !== initialState.chatModelSmall
  useUnsavedChangesGuard(isDirty)

  return {
    provider,
    setProvider: handleProviderChange,
    apiKey,
    setApiKey,
    endpoint,
    setEndpoint,
    showApiKey,
    toggleApiKeyVisibility,
    chatModelLarge,
    setChatModelLarge,
    chatModelSmall,
    setChatModelSmall,
    models,
    noSupportedModels,
    maskedApiKey,
    hasExistingConfig: existingConfig != null,
    hasModels: models.length > 0,
    canSave,
    handleFetchModels,
    handleSave,
  }
}
