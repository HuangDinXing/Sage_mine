"use client"

import { useState } from "react"

import { useUnsavedChangesGuard } from "@/components/layout/unsaved-changes-guard"
import { Field, FieldGroup, FieldSeparator } from "@/components/ui/field"
import {
  buildConfigUpdate,
  ConversionModeSection,
  LanguageSection,
  ProviderRequiredAlert,
  SaveButton,
  SettingsPageShell,
  UiLanguageSection,
  useUserConfig,
} from "@/features/settings"
import type {
  ConversionMode,
  Language,
  UserConfigResponse,
  UserConfigUpdate,
} from "@/features/settings"

const GeneralSettingsForm = ({
  userConfig,
  updateUserConfig,
  isUpdating,
}: {
  userConfig: UserConfigResponse
  updateUserConfig: (update: UserConfigUpdate) => Promise<UserConfigResponse>
  isUpdating: boolean
}) => {
  const [language, setLanguage] = useState<Language>(userConfig.language)
  const [conversionMode, setConversionMode] = useState<ConversionMode>(userConfig.conversion_mode)

  const hasProviderConfig = Boolean(userConfig.provider_config)
  const isDirty = language !== userConfig.language || conversionMode !== userConfig.conversion_mode
  useUnsavedChangesGuard(isDirty)

  const handleSave = async () => {
    const update = buildConfigUpdate(userConfig, {
      language,
      conversion_mode: conversionMode,
    })
    if (update) {
      await updateUserConfig(update)
    }
  }

  return (
    <FieldGroup>
      {!hasProviderConfig ? <ProviderRequiredAlert /> : null}

      <UiLanguageSection />
      <FieldSeparator />
      <LanguageSection language={language} setLanguage={setLanguage} />
      <FieldSeparator />
      <ConversionModeSection
        conversionMode={conversionMode}
        setConversionMode={setConversionMode}
      />

      <Field orientation="horizontal">
        <SaveButton
          disabled={isUpdating || !hasProviderConfig}
          isSaving={isUpdating}
          onClick={handleSave}
        />
      </Field>
    </FieldGroup>
  )
}

export default function GeneralSettingsPage() {
  const { userConfig, isLoading, updateUserConfig, isUpdatingUserConfig } = useUserConfig()

  return (
    <SettingsPageShell isLoading={isLoading || !userConfig}>
      {userConfig ? (
        <GeneralSettingsForm
          isUpdating={isUpdatingUserConfig}
          updateUserConfig={updateUserConfig}
          userConfig={userConfig}
        />
      ) : null}
    </SettingsPageShell>
  )
}
