"use client"

import { useState } from "react"

import { Settings } from "lucide-react"

import { useUnsavedChangesGuard } from "@/components/layout/unsaved-changes-guard"
import { ConversionModeSection } from "@/components/settings/conversion-mode-section"
import { LanguageSection } from "@/components/settings/language-section"
import { ProviderRequiredAlert } from "@/components/settings/provider-required-alert"
import { SaveButton } from "@/components/settings/save-button"
import { SettingsPageShell } from "@/components/settings/settings-page-shell"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { buildConfigUpdate, useUserConfig } from "@/hooks/use-user-config"
import type {
  ConversionMode,
  Language,
  UserConfigResponse,
  UserConfigUpdate,
} from "@/types/user-config"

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
    <div className="space-y-6">
      {!hasProviderConfig ? <ProviderRequiredAlert /> : null}

      <Card>
        <CardHeader>
          <CardTitle>User Profile</CardTitle>
          <CardDescription>Update your user settings</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <LanguageSection language={language} setLanguage={setLanguage} />
          <ConversionModeSection
            conversionMode={conversionMode}
            setConversionMode={setConversionMode}
          />
        </CardContent>
      </Card>

      <SaveButton
        disabled={isUpdating || !hasProviderConfig}
        isSaving={isUpdating}
        onClick={handleSave}
      />
    </div>
  )
}

export default function GeneralSettingsPage() {
  const { userConfig, isLoading, updateUserConfig, isUpdatingUserConfig } = useUserConfig()

  return (
    <SettingsPageShell
      description="Update your user settings"
      icon={Settings}
      isLoading={isLoading || !userConfig}
      title="General"
    >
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
