"use client"

import { useSettingsForm } from "@/features/settings/hooks/use-settings-form"
import { useUserConfig } from "@/features/settings/hooks/use-user-config"
import { buildConfigUpdate } from "@/features/settings/lib/user-config"
import type {
  Rule,
  UserConfigResponse,
  UserConfigUpdate,
} from "@/features/settings/types/user-config"

import { ProviderRequiredAlert } from "../shared/provider-required-alert"
import { SaveButton } from "../shared/save-button"
import { SettingsPageShell } from "../shared/settings-page-shell"

import { CustomRulesEditor } from "./custom-rules-editor"

const getInitialRules = (
  userConfig: UserConfigResponse,
  defaultRules: Rule[] | undefined
): Rule[] => {
  const saved = userConfig.custom_rules
  return saved !== undefined && saved.length > 0 ? saved : (defaultRules ?? [])
}

const RulesSettingsForm = ({
  userConfig,
  defaultRules,
  updateUserConfig,
  isUpdating,
}: {
  userConfig: UserConfigResponse
  defaultRules: Rule[] | undefined
  updateUserConfig: (update: UserConfigUpdate) => Promise<UserConfigResponse>
  isUpdating: boolean
}) => {
  const hasProviderConfig = userConfig.provider_config != null

  const { values, setValues, handleSave } = useSettingsForm<{ customRules: Rule[] }>({
    initial: { customRules: getInitialRules(userConfig, defaultRules) },
    buildUpdate: ({ customRules }) => buildConfigUpdate(userConfig, { custom_rules: customRules }),
    save: updateUserConfig,
  })

  return (
    <div className="space-y-8">
      {!hasProviderConfig ? <ProviderRequiredAlert /> : null}

      <CustomRulesEditor
        defaultRules={defaultRules}
        isLoadingDefaults={false}
        rules={values.customRules}
        onChange={(customRules) => setValues({ customRules })}
      />

      <SaveButton
        disabled={isUpdating || !hasProviderConfig}
        isSaving={isUpdating}
        onClick={handleSave}
      />
    </div>
  )
}

export const RulesSettings = () => {
  const {
    userConfig,
    isLoading,
    updateUserConfig,
    isUpdatingUserConfig,
    defaultRules,
    isLoadingDefaultRules,
  } = useUserConfig()

  return (
    <SettingsPageShell isLoading={isLoading || isLoadingDefaultRules || userConfig == null}>
      {userConfig != null ? (
        <RulesSettingsForm
          defaultRules={defaultRules}
          isUpdating={isUpdatingUserConfig}
          updateUserConfig={updateUserConfig}
          userConfig={userConfig}
        />
      ) : null}
    </SettingsPageShell>
  )
}
