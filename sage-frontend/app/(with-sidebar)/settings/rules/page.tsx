"use client"

import { useState } from "react"

import { ListChecks } from "lucide-react"

import { useUnsavedChangesGuard } from "@/components/layout/unsaved-changes-guard"
import CustomRulesEditor from "@/components/settings/custom-rules-editor"
import { ProviderRequiredAlert } from "@/components/settings/provider-required-alert"
import { SaveButton } from "@/components/settings/save-button"
import { SettingsPageShell } from "@/components/settings/settings-page-shell"
import { buildConfigUpdate, useUserConfig } from "@/hooks/use-user-config"
import type { Rule, UserConfigResponse, UserConfigUpdate } from "@/types/user-config"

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
    <div className="space-y-6">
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
    <SettingsPageShell
      description="Manage your thesis review rules"
      icon={ListChecks}
      isLoading={isLoading || isLoadingDefaultRules || !userConfig}
      title="Custom Rules"
      widthClassName="max-w-4xl"
    >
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
