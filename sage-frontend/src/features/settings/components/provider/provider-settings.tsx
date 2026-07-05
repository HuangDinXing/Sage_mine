"use client"

import { useProviderForm } from "@/features/settings/hooks/use-provider-form"
import { useUserConfig } from "@/features/settings/hooks/use-user-config"
import type {
  ListModelsRequest,
  ModelInfo,
  UserConfigResponse,
  UserConfigUpdate,
} from "@/features/settings/types/user-config"

import { SaveButton } from "../shared/save-button"
import { SettingsPageShell } from "../shared/settings-page-shell"

import { ProviderForm } from "./provider-form"

interface ProviderSettingsFormProps {
  userConfig: UserConfigResponse
  updateUserConfig: (update: UserConfigUpdate) => Promise<UserConfigResponse>
  isUpdating: boolean
  listModels: (request: ListModelsRequest) => Promise<ModelInfo[]>
  isListingModels: boolean
  listModelsError: Error | null
  resetListModelsError: () => void
}

const ProviderSettingsForm = ({
  userConfig,
  updateUserConfig,
  isUpdating,
  listModels,
  isListingModels,
  listModelsError,
  resetListModelsError,
}: ProviderSettingsFormProps) => {
  const form = useProviderForm({
    userConfig,
    updateUserConfig,
    listModels,
    isListingModels,
    resetListModelsError,
  })

  return (
    <div className="space-y-8">
      <ProviderForm
        apiKey={form.apiKey}
        chatModelLarge={form.chatModelLarge}
        chatModelSmall={form.chatModelSmall}
        endpoint={form.endpoint}
        hasExistingConfig={form.hasExistingConfig}
        isListingModels={isListingModels}
        listModelsError={listModelsError}
        maskedApiKey={form.maskedApiKey}
        models={form.models}
        noSupportedModels={form.noSupportedModels}
        provider={form.provider}
        setApiKey={form.setApiKey}
        setChatModelLarge={form.setChatModelLarge}
        setChatModelSmall={form.setChatModelSmall}
        setEndpoint={form.setEndpoint}
        setProvider={form.setProvider}
        showApiKey={form.showApiKey}
        toggleApiKeyVisibility={form.toggleApiKeyVisibility}
        onFetchModels={form.handleFetchModels}
      />

      <div>
        <SaveButton
          disabled={isUpdating || isListingModels || !form.canSave}
          isSaving={isUpdating}
          onClick={form.handleSave}
        />
      </div>
    </div>
  )
}

export const ProviderSettings = () => {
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
    <SettingsPageShell isLoading={isLoading || userConfig == null}>
      {userConfig != null ? (
        <ProviderSettingsForm
          isListingModels={isListingModels}
          isUpdating={isUpdatingUserConfig}
          listModels={listModels}
          listModelsError={listModelsError}
          resetListModelsError={resetListModelsError}
          updateUserConfig={updateUserConfig}
          userConfig={userConfig}
        />
      ) : null}
    </SettingsPageShell>
  )
}
