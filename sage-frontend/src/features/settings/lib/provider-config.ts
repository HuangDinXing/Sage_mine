import { buildConfigUpdate } from "@/features/settings/lib/user-config"
import { LLMProvider, providerRequiresApiKey } from "@/features/settings/types/user-config"
import type {
  ListModelsRequest,
  ModelInfo,
  ProviderConfig,
  UserConfigResponse,
  UserConfigUpdate,
} from "@/features/settings/types/user-config"

// Pure helpers backing the provider settings form. Kept out of the React layer
// so the provider state machine (use-provider-form) and the route stay thin.

export const pickModel = (
  preferred: string,
  saved: string | undefined,
  models: ModelInfo[]
): string => {
  const target = preferred !== "" ? preferred : (saved ?? "")
  return target !== "" && models.some((m) => m.name === target) ? target : models[0].name
}

// Only sends the credential field the selected provider actually needs.
export const buildListModelsRequest = (
  provider: LLMProvider,
  apiKey: string,
  endpoint: string
): ListModelsRequest => {
  if (providerRequiresApiKey(provider)) {
    return apiKey !== "" ? { provider, api_key: apiKey } : { provider }
  }
  return endpoint !== "" ? { provider, endpoint } : { provider }
}

export const buildProviderConfig = ({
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

export const getInitialProviderFormState = (existingConfig: ProviderConfig | null | undefined) => {
  if (existingConfig == null) {
    return {
      provider: LLMProvider.OPENAI,
      endpoint: "",
      chatModelLarge: "",
      chatModelSmall: "",
      maskedApiKey: undefined as string | undefined,
    }
  }
  return {
    provider: existingConfig.provider,
    endpoint: "endpoint" in existingConfig ? existingConfig.endpoint : "",
    chatModelLarge: existingConfig.chat_model_large,
    chatModelSmall: existingConfig.chat_model_small,
    maskedApiKey: "api_key" in existingConfig ? existingConfig.api_key : undefined,
  }
}

// The provider page must stay savable for new users whose provider_config is
// still null, so it builds the full payload itself instead of relying on
// buildConfigUpdate's null-guard.
export const buildProviderUpdate = (
  userConfig: UserConfigResponse,
  providerConfig: ProviderConfig
): UserConfigUpdate =>
  buildConfigUpdate(userConfig, { provider_config: providerConfig }) ?? {
    language: userConfig.language,
    conversion_mode: userConfig.conversion_mode,
    reviewer_mode: userConfig.reviewer_mode,
    custom_rules: userConfig.custom_rules ?? [],
    provider_config: providerConfig,
  }
