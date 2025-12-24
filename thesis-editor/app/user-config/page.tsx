"use client"

import React, { useEffect, useState } from "react"

import { Eye, EyeOff, Key, Save, Trash2 } from "lucide-react"
import { useForm } from "react-hook-form"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Form, FormControl, FormDescription, FormItem, FormLabel } from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Skeleton } from "@/components/ui/skeleton"
import CustomRulesEditor from "@/components/user-config/custom-rules-editor"
import { useUserConfig } from "@/hooks/use-user-config"
import type { Rule } from "@/types/user-config"
import { isLanguage, Language, LANGUAGE_LABELS, LANGUAGE_OPTIONS } from "@/types/user-config"

const ConfigSkeleton = () => (
  <div className="container mx-auto max-w-2xl p-6">
    <Card>
      <CardHeader>
        <Skeleton className="h-8 w-48" />
        <Skeleton className="h-4 w-full" />
      </CardHeader>
      <CardContent className="space-y-4">
        <Skeleton className="h-10 w-full" />
        <Skeleton className="h-10 w-32" />
      </CardContent>
    </Card>
  </div>
)

const StatusIndicator = ({ hasApiKey, updatedAt }: { hasApiKey: boolean; updatedAt?: string }) => (
  <div className="rounded-lg border bg-muted/50 p-4">
    <div className="flex items-center justify-between">
      <div>
        <p className="text-sm font-medium">API Key Status</p>
        <p className="text-sm text-muted-foreground">
          {hasApiKey ? "You have configured an API key" : "No API key configured"}
        </p>
      </div>
      <div className={`h-3 w-3 rounded-full ${hasApiKey ? "bg-green-500" : "bg-gray-300"}`} />
    </div>
    {updatedAt ? (
      <p className="mt-2 text-xs text-muted-foreground">
        Last updated: {new Date(updatedAt).toLocaleString()}
      </p>
    ) : null}
  </div>
)

const InfoSection = () => (
  <div className="rounded-lg border bg-blue-50 p-4 dark:bg-blue-950/20">
    <h3 className="mb-2 text-sm font-medium text-blue-900 dark:text-blue-100">About API Keys</h3>
    <ul className="space-y-1 text-xs text-blue-800 dark:text-blue-200">
      <li>• Your API key is used to authenticate requests to external services</li>
      <li>• Keep your API key secure and do not share it with others</li>
      <li>• You can update or delete your API key at any time</li>
    </ul>
  </div>
)

const LanguageSection = ({
  language,
  setLanguage,
  isProcessing,
  isUpdatingLanguage,
  onSave,
}: {
  language: Language
  setLanguage: (l: Language) => void
  isProcessing: boolean
  isUpdatingLanguage: boolean
  onSave: () => Promise<void>
}) => {
  const form = useForm()

  return (
    <Form {...form}>
      <div className="space-y-4">
        <FormItem>
          <div className="flex items-center justify-between">
            <FormLabel>AI Agent Output Language</FormLabel>
          </div>
          <FormControl>
            <div className="flex items-center gap-3">
              <Select
                value={language}
                onValueChange={v => {
                  if (isLanguage(v)) {
                    setLanguage(v)
                  }
                }}
              >
                <SelectTrigger className="w-48">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {LANGUAGE_OPTIONS.map(key => (
                    <SelectItem key={key} value={key}>
                      {LANGUAGE_LABELS[key as Language]}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>

              <Button disabled={isProcessing} onClick={onSave}>
                {isUpdatingLanguage ? (
                  <>
                    <span className="mr-2 h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent" />
                    Saving...
                  </>
                ) : (
                  "Save Language"
                )}
              </Button>
            </div>
          </FormControl>
          <FormDescription>Select the language the AI Agent will use for responses</FormDescription>
        </FormItem>
      </div>
    </Form>
  )
}

const ApiKeySection = ({
  apiKey,
  setApiKey,
  showApiKey,
  toggleApiKeyVisibility,
  onSubmit,
  onDelete,
  isProcessing,
  isSettingApiKey,
  isDeletingApiKey,
  hasApiKey,
}: {
  apiKey: string
  setApiKey: (v: string) => void
  showApiKey: boolean
  toggleApiKeyVisibility: () => void
  onSubmit: (e: React.FormEvent) => Promise<void>
  onDelete: () => Promise<void>
  isProcessing: boolean
  isSettingApiKey: boolean
  isDeletingApiKey: boolean
  hasApiKey: boolean
}) => (
  <form className="space-y-4" onSubmit={onSubmit}>
    <div className="space-y-2">
      <Label htmlFor="api-key">API Key</Label>
      <div className="relative">
        <Input
          className="pr-10"
          disabled={isProcessing}
          id="api-key"
          placeholder="Enter your API key"
          type={showApiKey ? "text" : "password"}
          value={apiKey}
          onChange={e => setApiKey(e.target.value)}
        />
        <Button
          className="absolute right-0 top-0 h-full px-3"
          disabled={isProcessing}
          size="icon"
          type="button"
          variant="ghost"
          onClick={toggleApiKeyVisibility}
        >
          {showApiKey ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
        </Button>
      </div>
      <p className="text-xs text-muted-foreground">
        Your API key will be securely stored and encrypted
      </p>
    </div>

    <div className="flex flex-wrap gap-2">
      <Button className="w-auto flex-shrink-0" disabled={isProcessing || !apiKey.trim()} type="submit">
        {isSettingApiKey ? (
          <>
            <span className="mr-2 h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent" />
            Saving...
          </>
        ) : (
          <>
            <Save className="mr-2 h-4 w-4" />
            {hasApiKey ? "Update API Key" : "Save API Key"}
          </>
        )}
      </Button>

      {hasApiKey ? (
        <Button
          className="w-auto flex-shrink-0"
          disabled={isProcessing}
          type="button"
          variant="destructive"
          onClick={onDelete}
        >
          {isDeletingApiKey ? (
            <>
              <span className="mr-2 h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent" />
              Deleting...
            </>
          ) : (
            <>
              <Trash2 className="mr-2 h-4 w-4" />
              Delete API Key
            </>
          )}
        </Button>
      ) : null}
    </div>
  </form>
)

export default function UserConfigPage() {
  const {
    userConfig,
    isLoading,
    updateUserConfig,
    isUpdatingUserConfig,
    defaultRules,
    isLoadingDefaultRules,
    setApiKey: saveApiKey,
    deleteApiKey,
    isSettingApiKey,
    isDeletingApiKey,
  } = useUserConfig()

  const [apiKey, setApiKey] = useState("")
  const [showApiKey, setShowApiKey] = useState(false)
  const [language, setLanguage] = useState<Language>(userConfig?.language ?? Language.EN)

  const [customRulesState, setCustomRulesState] = useState<Rule[]>(
    userConfig?.custom_rules ?? defaultRules ?? []
  )

  useEffect(() => {
    if (userConfig?.language) {
      setLanguage(userConfig.language)
    }
  }, [userConfig?.language])

  useEffect(() => {
    // Keep local custom rules in sync with server/defaults
    if (userConfig?.custom_rules) {
      setCustomRulesState(userConfig.custom_rules)
    } else if (
      defaultRules &&
      (!userConfig?.custom_rules || userConfig.custom_rules.length === 0)
    ) {
      setCustomRulesState(defaultRules)
    }
  }, [userConfig?.custom_rules, defaultRules])

  const handleSaveCustomRules = async (rules: Rule[]) => {
    await updateUserConfig({ language, custom_rules: rules })
  }

  const handleApiKeySubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    if (!apiKey.trim()) {
      return
    }

    await saveApiKey({ api_key: apiKey })
    setApiKey("")
    setShowApiKey(false)
  }

  const handleDelete = async () => {
    if (!confirm("Are you sure you want to delete your API key?")) {
      return
    }

    await deleteApiKey()
  }

  const toggleApiKeyVisibility = () => {
    setShowApiKey(!showApiKey)
  }

  const handleLanguageSave = async () => {
    await updateUserConfig({ language, custom_rules: customRulesState })
  }

  if (isLoading) {
    return <ConfigSkeleton />
  }

  const isProcessing = isSettingApiKey || isUpdatingUserConfig || isDeletingApiKey
  const hasApiKey = Boolean(userConfig?.has_api_key)

  return (
    <div className="container mx-auto max-w-4xl p-6">
      <div className="mb-4">
        <div className="flex items-center gap-2 text-lg font-semibold">
          <Key className="h-5 w-5" />
          <span>User Configuration</span>
        </div>
        <p className="text-sm text-muted-foreground">Manage your API key and user settings</p>
      </div>

      <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
        <Card className="h-full">
          <CardHeader>
            <CardTitle>User Profile</CardTitle>
            <CardDescription>Update your user settings</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <LanguageSection
                isProcessing={isProcessing}
                isUpdatingLanguage={isUpdatingUserConfig}
                language={language}
                setLanguage={setLanguage}
                onSave={handleLanguageSave}
              />
            </div>
          </CardContent>
        </Card>

        <Card className="h-full">
          <CardHeader>
            <CardTitle>API Key</CardTitle>
            <CardDescription>Manage and secure your API key</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <StatusIndicator hasApiKey={hasApiKey} updatedAt={userConfig?.updated_at} />

            <ApiKeySection
              apiKey={apiKey}
              hasApiKey={hasApiKey}
              isDeletingApiKey={isDeletingApiKey}
              isProcessing={isProcessing}
              isSettingApiKey={isSettingApiKey}
              setApiKey={setApiKey}
              showApiKey={showApiKey}
              toggleApiKeyVisibility={toggleApiKeyVisibility}
              onDelete={handleDelete}
              onSubmit={handleApiKeySubmit}
            />

            <InfoSection />
          </CardContent>
        </Card>

        <div className="md:col-span-2">
          <CustomRulesEditor
            defaultRules={defaultRules}
            isLoadingDefaults={isLoadingDefaultRules}
            isSaving={isUpdatingUserConfig}
            rules={customRulesState}
            onChange={setCustomRulesState}
            onSave={handleSaveCustomRules}
          />
        </div>
      </div>
    </div>
  )
}
