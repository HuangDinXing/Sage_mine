"use client"

import { useState } from "react"

import { AlertCircle, Loader2, Save, Settings } from "lucide-react"

import Link from "next/link"

import { ConversionModeSection } from "@/components/settings/conversion-mode-section"
import { LanguageSection } from "@/components/settings/language-section"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Skeleton } from "@/components/ui/skeleton"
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
      {!hasProviderConfig ? (
        <Alert>
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>
            Configure your{" "}
            <Link className="underline" href="/settings/provider">
              LLM provider
            </Link>{" "}
            first to enable saving settings.
          </AlertDescription>
        </Alert>
      ) : null}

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

export default function GeneralSettingsPage() {
  const { userConfig, isLoading, updateUserConfig, isUpdatingUserConfig } = useUserConfig()

  return (
    <div className="container mx-auto max-w-2xl p-6">
      <div className="mb-6">
        <div className="flex items-center gap-2 text-lg font-semibold">
          <Settings className="h-5 w-5" />
          <span>General</span>
        </div>
        <p className="text-sm text-muted-foreground">Update your user settings</p>
      </div>

      {isLoading || !userConfig ? (
        <div className="space-y-4">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-32" />
        </div>
      ) : (
        <GeneralSettingsForm
          isUpdating={isUpdatingUserConfig}
          updateUserConfig={updateUserConfig}
          userConfig={userConfig}
        />
      )}
    </div>
  )
}
