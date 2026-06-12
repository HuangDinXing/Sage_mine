"use client"

import { useState } from "react"

import { ListChecks } from "lucide-react"

import { ProviderRequiredAlert } from "@/components/settings/provider-required-alert"
import { SaveButton } from "@/components/settings/save-button"
import { SettingsPageShell } from "@/components/settings/settings-page-shell"
import CustomRulesEditor from "@/components/user-config/custom-rules-editor"
import { buildConfigUpdate, useUserConfig } from "@/hooks/use-user-config"
import type { Rule, UserConfigResponse, UserConfigUpdate } from "@/types/user-config"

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
  const [customRules, setCustomRules] = useState<Rule[]>(
    userConfig.custom_rules?.length ? userConfig.custom_rules : (defaultRules ?? [])
  )

  const hasProviderConfig = Boolean(userConfig.provider_config)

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
        isSaving={isUpdating}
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
