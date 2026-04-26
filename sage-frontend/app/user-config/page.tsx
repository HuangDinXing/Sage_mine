"use client"

import { useCallback, useEffect, useState } from "react"

import { AlertCircle, Eye, EyeOff, Loader2, RefreshCw, Save, Settings } from "lucide-react"
import { useForm } from "react-hook-form"

import { Alert, AlertDescription } from "@/components/ui/alert"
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
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import AffiliationForm from "@/components/user-config/affiliation-form"
import CustomRulesEditor from "@/components/user-config/custom-rules-editor"
import { useAffiliation } from "@/hooks/use-affiliation"
import { useUserConfig } from "@/hooks/use-user-config"
import type { ModelInfo, ProviderConfig, Rule } from "@/types/user-config"
import {
  CONVERSION_MODE_LABELS,
  CONVERSION_MODE_OPTIONS,
  ConversionMode,
  isConversionMode,
  isLanguage,
  isLLMProvider,
  Language,
  LANGUAGE_LABELS,
  LANGUAGE_OPTIONS,
  LLMProvider,
  PROVIDER_LABELS,
  PROVIDER_OPTIONS,
  providerRequiresApiKey,
} from "@/types/user-config"

const LanguageSection = ({
  language,
  setLanguage,
}: {
  language: Language
  setLanguage: (l: Language) => void
}) => {
  const form = useForm()

  return (
    <Form {...form}>
      <div className="space-y-4">
        <FormItem>
          <FormLabel>AI Agent Output Language</FormLabel>
          <FormControl>
            <Select
              value={language}
              onValueChange={v => {
                if (isLanguage(v)) {
                  setLanguage(v)
                }
              }}
            >
              <SelectTrigger className="w-full">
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
          </FormControl>
          <FormDescription>Select the language the AI Agent will use for responses</FormDescription>
        </FormItem>
      </div>
    </Form>
  )
}

const ConversionModeSection = ({
  conversionMode,
  setConversionMode,
}: {
  conversionMode: ConversionMode
  setConversionMode: (m: ConversionMode) => void
}) => {
  const form = useForm()

  return (
    <Form {...form}>
      <div className="space-y-4">
        <FormItem>
          <FormLabel>File Conversion Mode</FormLabel>
          <FormControl>
            <Select
              value={conversionMode}
              onValueChange={v => {
                if (isConversionMode(v)) {
                  setConversionMode(v)
                }
              }}
            >
              <SelectTrigger className="w-full">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {CONVERSION_MODE_OPTIONS.map(key => (
                  <SelectItem key={key} value={key}>
                    {CONVERSION_MODE_LABELS[key as ConversionMode]}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </FormControl>
          <FormDescription>
            Select the backend used to convert PDF files (DOCX always uses Docling)
          </FormDescription>
        </FormItem>
      </div>
    </Form>
  )
}

const ProviderSection = ({
  provider,
  setProvider,
  apiKey,
  setApiKey,
  endpoint,
  setEndpoint,
  chatModelLarge,
  setChatModelLarge,
  chatModelSmall,
  setChatModelSmall,
  models,
  isListingModels,
  listModelsError,
  onFetchModels,
  showApiKey,
  toggleApiKeyVisibility,
  maskedApiKey,
  hasExistingConfig,
}: {
  provider: LLMProvider
  setProvider: (p: LLMProvider) => void
  apiKey: string
  setApiKey: (v: string) => void
  endpoint: string
  setEndpoint: (v: string) => void
  chatModelLarge: string
  setChatModelLarge: (v: string) => void
  chatModelSmall: string
  setChatModelSmall: (v: string) => void
  models: ModelInfo[]
  isListingModels: boolean
  listModelsError: Error | null
  onFetchModels: () => void
  showApiKey: boolean
  toggleApiKeyVisibility: () => void
  maskedApiKey?: string
  hasExistingConfig: boolean
}) => {
  const requiresApiKey = providerRequiresApiKey(provider)
  const hasModels = models.length > 0

  return (
    <div className="space-y-4">
      <div className="space-y-2">
        <Label>Provider</Label>
        <Select
          value={provider}
          onValueChange={v => {
            if (isLLMProvider(v)) {
              setProvider(v)
            }
          }}
        >
          <SelectTrigger className="w-full">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {PROVIDER_OPTIONS.map(p => (
              <SelectItem key={p} value={p}>
                {PROVIDER_LABELS[p]}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {requiresApiKey ? (
        <div className="space-y-2">
          <Label htmlFor="api-key">API Key</Label>
          <div className="relative">
            <Input
              className="pr-10"
              id="api-key"
              placeholder={maskedApiKey || "Enter your API key"}
              type={showApiKey ? "text" : "password"}
              value={apiKey}
              onChange={e => setApiKey(e.target.value)}
            />
            <Button
              className="absolute right-0 top-0 h-full px-3"
              size="icon"
              type="button"
              variant="ghost"
              onClick={toggleApiKeyVisibility}
            >
              {showApiKey ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
            </Button>
          </div>
          {maskedApiKey && !apiKey ? (
            <p className="text-xs text-muted-foreground">
              Current key: {maskedApiKey} (enter new key to update)
            </p>
          ) : (
            <p className="text-xs text-muted-foreground">
              Your API key will be securely stored and encrypted
            </p>
          )}
        </div>
      ) : (
        <div className="space-y-2">
          <Label htmlFor="endpoint">Endpoint</Label>
          <Input
            id="endpoint"
            placeholder="http://localhost:11434"
            value={endpoint}
            onChange={e => setEndpoint(e.target.value)}
          />
          <p className="text-xs text-muted-foreground">Enter your Ollama server endpoint</p>
        </div>
      )}

      <Button
        className="w-full"
        disabled={isListingModels || (requiresApiKey ? !apiKey && !hasExistingConfig : !endpoint)}
        type="button"
        variant="outline"
        onClick={onFetchModels}
      >
        {isListingModels ? (
          <>
            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            Fetching Models...
          </>
        ) : (
          <>
            <RefreshCw className="mr-2 h-4 w-4" />
            Fetch Available Models
          </>
        )}
      </Button>

      {listModelsError ? (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertDescription>
            Failed to fetch models. Please check your {requiresApiKey ? "API key" : "endpoint"} and
            try again.
          </AlertDescription>
        </Alert>
      ) : null}

      {hasModels ? (
        <>
          <div className="space-y-2">
            <Label>Large Model</Label>
            <p className="text-xs text-muted-foreground">
              Used for agent conversations, rule review, and full-text extraction
            </p>
            <Select value={chatModelLarge} onValueChange={setChatModelLarge}>
              <SelectTrigger className="w-full">
                <SelectValue placeholder="Select a large model" />
              </SelectTrigger>
              <SelectContent>
                {models.map(m => (
                  <SelectItem key={m.name} value={m.name}>
                    {m.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <Label>Small Model</Label>
            <p className="text-xs text-muted-foreground">
              Used for section classification, metadata/references extraction, and image analysis
            </p>
            <Select value={chatModelSmall} onValueChange={setChatModelSmall}>
              <SelectTrigger className="w-full">
                <SelectValue placeholder="Select a small model" />
              </SelectTrigger>
              <SelectContent>
                {models.map(m => (
                  <SelectItem key={m.name} value={m.name}>
                    {m.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        </>
      ) : null}
    </div>
  )
}

export default function UserConfigPage() {
  const {
    userConfig,
    isLoading,
    updateUserConfig,
    isUpdatingUserConfig,
    defaultRules,
    isLoadingDefaultRules,
    listModels,
    isListingModels,
    listModelsError,
    resetListModelsError,
  } = useUserConfig()

  const { affiliation, isLoading: isLoadingAffiliation, upsertAffiliation, isUpserting } =
    useAffiliation()

  // Language state
  const [language, setLanguage] = useState<Language>(userConfig?.language ?? Language.EN)

  // Conversion mode state
  const [conversionMode, setConversionMode] = useState<ConversionMode>(
    userConfig?.conversion_mode ?? ConversionMode.DOCLING
  )

  // Provider state
  const [provider, setProvider] = useState<LLMProvider>(
    userConfig?.provider_config?.provider ?? LLMProvider.OPENAI
  )
  const [apiKey, setApiKey] = useState("")
  const [endpoint, setEndpoint] = useState("")
  const [showApiKey, setShowApiKey] = useState(false)
  const [chatModelLarge, setChatModelLarge] = useState("")
  const [chatModelSmall, setChatModelSmall] = useState("")
  const [models, setModels] = useState<ModelInfo[]>([])

  // Custom rules state
  const [customRulesState, setCustomRulesState] = useState<Rule[]>(
    userConfig?.custom_rules ?? defaultRules ?? []
  )

  // Get masked API key from existing config
  const existingConfig = userConfig?.provider_config
  const maskedApiKey =
    existingConfig && "api_key" in existingConfig ? existingConfig.api_key : undefined

  // Sync language from server
  useEffect(() => {
    if (userConfig?.language) {
      setLanguage(userConfig.language)
    }
  }, [userConfig?.language])

  // Sync conversion mode from server
  useEffect(() => {
    if (userConfig?.conversion_mode) {
      setConversionMode(userConfig.conversion_mode)
    }
  }, [userConfig?.conversion_mode])

  // Sync provider config from server
  useEffect(() => {
    if (existingConfig) {
      setProvider(existingConfig.provider)
      setChatModelLarge(existingConfig.chat_model_large)
      setChatModelSmall(existingConfig.chat_model_small)

      if ("endpoint" in existingConfig) {
        setEndpoint(existingConfig.endpoint)
      }
    }
  }, [existingConfig])

  // Sync custom rules from server/defaults
  useEffect(() => {
    if (userConfig?.custom_rules) {
      setCustomRulesState(userConfig.custom_rules)
    } else if (
      defaultRules &&
      (!userConfig?.custom_rules || userConfig.custom_rules.length === 0)
    ) {
      setCustomRulesState(defaultRules)
    }
  }, [userConfig?.custom_rules, defaultRules])

  // Auto-fetch models when page loads with existing config
  // Only trigger after provider state has been synced
  useEffect(() => {
    if (
      existingConfig &&
      provider === existingConfig.provider &&
      models.length === 0 &&
      !isListingModels
    ) {
      handleFetchModels()
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [existingConfig, provider])

  // Reset models when provider changes
  const handleProviderChange = (newProvider: LLMProvider) => {
    if (newProvider !== provider) {
      setProvider(newProvider)
      setModels([])
      setChatModelLarge("")
      setChatModelSmall("")
      setApiKey("")
      setEndpoint("")
      resetListModelsError()
    }
  }

  const handleFetchModels = useCallback(async () => {
    resetListModelsError()

    const requiresApiKey = providerRequiresApiKey(provider)

    try {
      const result = await listModels({
        provider,
        ...(requiresApiKey && apiKey ? { api_key: apiKey } : {}),
        ...(!requiresApiKey && endpoint ? { endpoint } : {}),
      })

      setModels(result)

      if (result.length > 0) {
        const savedLarge =
          existingConfig?.provider === provider ? existingConfig.chat_model_large : undefined
        const savedSmall =
          existingConfig?.provider === provider ? existingConfig.chat_model_small : undefined

        const targetLarge = chatModelLarge || savedLarge
        setChatModelLarge(
          targetLarge && result.some(m => m.name === targetLarge) ? targetLarge : result[0].name
        )

        const targetSmall = chatModelSmall || savedSmall
        setChatModelSmall(
          targetSmall && result.some(m => m.name === targetSmall) ? targetSmall : result[0].name
        )
      }
    } catch {
      // Error is handled by mutation
    }
  }, [
    provider,
    apiKey,
    endpoint,
    chatModelLarge,
    chatModelSmall,
    listModels,
    resetListModelsError,
    existingConfig,
  ])

  const handleSave = async () => {
    const requiresApiKey = providerRequiresApiKey(provider)

    let providerConfig: ProviderConfig

    if (requiresApiKey) {
      providerConfig = {
        provider: provider as LLMProvider.GOOGLE | LLMProvider.OPENAI,
        api_key: apiKey || (maskedApiKey ?? ""),
        chat_model_large: chatModelLarge,
        chat_model_small: chatModelSmall,
      }
    } else {
      providerConfig = {
        provider: LLMProvider.OLLAMA,
        endpoint,
        chat_model_large: chatModelLarge,
        chat_model_small: chatModelSmall,
      }
    }

    await updateUserConfig({
      language,
      custom_rules: customRulesState,
      provider_config: providerConfig,
      conversion_mode: conversionMode,
    })
  }

  const toggleApiKeyVisibility = () => {
    setShowApiKey(!showApiKey)
  }

  const isProcessing = isUpdatingUserConfig || isListingModels
  const hasModels = models.length > 0
  const canSave = hasModels && chatModelLarge && chatModelSmall

  return (
    <div className="container mx-auto max-w-4xl p-6">
      <div className="mb-6">
        <div className="flex items-center gap-2 text-lg font-semibold">
          <Settings className="h-5 w-5" />
          <span>User Configuration</span>
        </div>
        <p className="text-sm text-muted-foreground">Manage your LLM provider and user settings</p>
      </div>

      <Tabs defaultValue="settings">
        <TabsList className="mb-6 w-full">
          <TabsTrigger className="flex-1" value="settings">
            Settings
          </TabsTrigger>
          <TabsTrigger className="flex-1" value="affiliation">
            Affiliation
          </TabsTrigger>
          <TabsTrigger className="flex-1" value="custom-rules">
            Custom Rules
          </TabsTrigger>
        </TabsList>

        {/* ── Settings Tab ── */}
        <TabsContent value="settings" className="space-y-6">
          {isLoading ? (
            <div className="space-y-4">
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-32" />
            </div>
          ) : (
            <>
              <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
                <Card className="h-full">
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

                <Card className="h-full">
                  <CardHeader>
                    <CardTitle>LLM Provider</CardTitle>
                    <CardDescription>Configure your AI model provider</CardDescription>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <ProviderSection
                      apiKey={apiKey}
                      chatModelLarge={chatModelLarge}
                      chatModelSmall={chatModelSmall}
                      endpoint={endpoint}
                      hasExistingConfig={Boolean(existingConfig)}
                      isListingModels={isListingModels}
                      listModelsError={listModelsError}
                      maskedApiKey={maskedApiKey}
                      models={models}
                      provider={provider}
                      setApiKey={setApiKey}
                      setChatModelLarge={setChatModelLarge}
                      setChatModelSmall={setChatModelSmall}
                      setEndpoint={setEndpoint}
                      setProvider={handleProviderChange}
                      showApiKey={showApiKey}
                      toggleApiKeyVisibility={toggleApiKeyVisibility}
                      onFetchModels={handleFetchModels}
                    />
                  </CardContent>
                </Card>
              </div>

              <Button
                className="w-full"
                disabled={isProcessing || !canSave}
                onClick={handleSave}
              >
                {isUpdatingUserConfig ? (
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
            </>
          )}
        </TabsContent>

        {/* ── Affiliation Tab ── */}
        <TabsContent value="affiliation">
          <Card>
            <CardHeader>
              <CardTitle>Affiliation</CardTitle>
              <CardDescription>
                Enter your institution details. This information is used to identify your academic
                or organizational affiliation.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <AffiliationForm
                affiliation={affiliation}
                isLoading={isLoadingAffiliation}
                isUpserting={isUpserting}
                upsertAffiliation={upsertAffiliation}
              />
            </CardContent>
          </Card>
        </TabsContent>

        {/* ── Custom Rules Tab ── */}
        <TabsContent value="custom-rules" className="space-y-6">
          <CustomRulesEditor
            defaultRules={defaultRules}
            isLoadingDefaults={isLoadingDefaultRules}
            isSaving={isUpdatingUserConfig}
            rules={customRulesState}
            onChange={setCustomRulesState}
          />

          <Button
            className="w-full"
            disabled={isProcessing || !canSave}
            onClick={handleSave}
          >
            {isUpdatingUserConfig ? (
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
        </TabsContent>
      </Tabs>
    </div>
  )
}
