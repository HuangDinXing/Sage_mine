"use client"

import { useState } from "react"

import { useUnsavedChangesGuard } from "@/components/layout/unsaved-changes-guard"
import {
  buildConfigUpdate,
  CustomRulesEditor,
  ProviderRequiredAlert,
  SaveButton,
  SettingsPageShell,
  useUserConfig,
} from "@/features/settings"
import type { Rule, UserConfigResponse, UserConfigUpdate } from "@/features/settings"

const getInitialRules = (userConfig: UserConfigResponse, defaultRules: Rule[] | undefined) =>
  userConfig.custom_rules?.length ? userConfig.custom_rules : (defaultRules ?? [])

const CustomRulesForm = ({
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
  const [customRules, setCustomRules] = useState<Rule[]>(() =>
    getInitialRules(userConfig, defaultRules)
  )

  const hasProviderConfig = Boolean(userConfig.provider_config)
  const isDirty =
    JSON.stringify(customRules) !== JSON.stringify(getInitialRules(userConfig, defaultRules))
  useUnsavedChangesGuard(isDirty)

  const handleSave = async () => {
    const update = buildConfigUpdate(userConfig, { custom_rules: customRules })
    if (update) {
      await updateUserConfig(update)
    }
  }

  return (
    <div className="space-y-8">
      {!hasProviderConfig ? <ProviderRequiredAlert /> : null}

      <CustomRulesEditor
        defaultRules={defaultRules}
        isLoadingDefaults={false}
        rules={customRules}
        onChange={setCustomRules}
      />

      <SaveButton
        disabled={isUpdating || !hasProviderConfig}
        isSaving={isUpdating}
        onClick={handleSave}
      />
    </div>
  )
}

export default function CustomRulesSettingsPage() {
  const {
    userConfig,
    isLoading,
    updateUserConfig,
    isUpdatingUserConfig,
    defaultRules,
    isLoadingDefaultRules,
  } = useUserConfig()

  return (
    <SettingsPageShell isLoading={isLoading || isLoadingDefaultRules || !userConfig}>
      {userConfig ? (
        <CustomRulesForm
          defaultRules={defaultRules}
          isUpdating={isUpdatingUserConfig}
          updateUserConfig={updateUserConfig}
          userConfig={userConfig}
        />
      ) : null}
    </SettingsPageShell>
  )
}
