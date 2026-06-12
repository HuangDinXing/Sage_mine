"use client"

import { useState } from "react"

import { AlertCircle, ListChecks, Loader2, Save } from "lucide-react"

import Link from "next/link"

import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Skeleton } from "@/components/ui/skeleton"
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
      {!hasProviderConfig ? (
        <Alert>
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>
            Configure your{" "}
            <Link className="underline" href="/settings/provider">
              LLM provider
            </Link>{" "}
            first to enable saving rules.
          </AlertDescription>
        </Alert>
      ) : null}

      <CustomRulesEditor
        defaultRules={defaultRules}
        isLoadingDefaults={false}
        isSaving={isUpdating}
        rules={customRules}
        onChange={setCustomRules}
      />

      <Button className="w-full" disabled={isUpdating || !hasProviderConfig} onClick={handleSave}>
        {isUpdating ? (
          <>
            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            Saving...
          </>
        ) : (
          <>
            <Save className="mr-2 h-4 w-4" />
            Save Configuration
          </>
        )}
      </Button>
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
    <div className="container mx-auto max-w-4xl p-6">
      <div className="mb-6">
        <div className="flex items-center gap-2 text-lg font-semibold">
          <ListChecks className="h-5 w-5" />
          <span>Custom Rules</span>
        </div>
        <p className="text-sm text-muted-foreground">Manage your thesis review rules</p>
      </div>

      {isLoading || isLoadingDefaultRules || !userConfig ? (
        <div className="space-y-4">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-32" />
        </div>
      ) : (
        <CustomRulesForm
          defaultRules={defaultRules}
          isUpdating={isUpdatingUserConfig}
          updateUserConfig={updateUserConfig}
          userConfig={userConfig}
        />
      )}
    </div>
  )
}
