"use client"

import { Field, FieldGroup, FieldSeparator } from "@/components/ui/field"
import { useSettingsForm } from "@/features/settings/hooks/use-settings-form"
import { useUserConfig } from "@/features/settings/hooks/use-user-config"
import { buildConfigUpdate } from "@/features/settings/lib/user-config"
import type {
  ConversionMode,
  Language,
  UserConfigResponse,
  UserConfigUpdate,
} from "@/features/settings/types/user-config"

import { ProviderRequiredAlert } from "../shared/provider-required-alert"
import { SaveButton } from "../shared/save-button"
import { SettingsPageShell } from "../shared/settings-page-shell"

import { AppLanguageField } from "./app-language-field"
import { ConversionModeField } from "./conversion-mode-field"
import { UiLanguageField } from "./ui-language-field"

interface GeneralValues {
  language: Language
  conversionMode: ConversionMode
}

const GeneralSettingsForm = ({
  userConfig,
  updateUserConfig,
  isUpdating,
}: {
  userConfig: UserConfigResponse
  updateUserConfig: (update: UserConfigUpdate) => Promise<UserConfigResponse>
  isUpdating: boolean
}) => {
  const hasProviderConfig = userConfig.provider_config != null

  const { values, setValues, handleSave } = useSettingsForm<GeneralValues>({
    initial: { language: userConfig.language, conversionMode: userConfig.conversion_mode },
    buildUpdate: ({ language, conversionMode }) =>
      buildConfigUpdate(userConfig, { language, conversion_mode: conversionMode }),
    save: updateUserConfig,
  })

  return (
    <FieldGroup>
      {!hasProviderConfig ? <ProviderRequiredAlert /> : null}

      <UiLanguageField />
      <FieldSeparator />
      <AppLanguageField
        language={values.language}
        setLanguage={(language) => setValues((v) => ({ ...v, language }))}
      />
      <FieldSeparator />
      <ConversionModeField
        conversionMode={values.conversionMode}
        setConversionMode={(conversionMode) => setValues((v) => ({ ...v, conversionMode }))}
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

export const GeneralSettings = () => {
  const { userConfig, isLoading, updateUserConfig, isUpdatingUserConfig } = useUserConfig()

  return (
    <SettingsPageShell isLoading={isLoading || userConfig == null}>
      {userConfig != null ? (
        <GeneralSettingsForm
          isUpdating={isUpdatingUserConfig}
          updateUserConfig={updateUserConfig}
          userConfig={userConfig}
        />
      ) : null}
    </SettingsPageShell>
  )
}
