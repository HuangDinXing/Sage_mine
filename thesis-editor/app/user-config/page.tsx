"use client"

import { useState } from "react"

import { Eye, EyeOff, Key, Save, Trash2 } from "lucide-react"

import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Skeleton } from "@/components/ui/skeleton"
import { useUserConfig } from "@/hooks/use-user-config"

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

export default function UserConfigPage() {
  const { userConfig, isLoading, updateConfig, deleteConfig, isUpdating, isDeleting } =
    useUserConfig()

  const [apiKey, setApiKey] = useState("")
  const [showApiKey, setShowApiKey] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError(null)

    if (!apiKey.trim()) {
      setError("API Key cannot be empty")
      return
    }

    try {
      await updateConfig({ api_key: apiKey })
      setApiKey("")
      setShowApiKey(false)
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update API key")
    }
  }

  const handleDelete = async () => {
    if (!confirm("Are you sure you want to delete your API key?")) {
      return
    }

    setError(null)

    try {
      await deleteConfig()
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete API key")
    }
  }

  const toggleApiKeyVisibility = () => {
    setShowApiKey(!showApiKey)
  }

  const handleApiKeyChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setApiKey(e.target.value)
  }

  if (isLoading) {
    return <ConfigSkeleton />
  }

  const isProcessing = isUpdating || isDeleting
  const hasApiKey = Boolean(userConfig?.has_api_key)

  return (
    <div className="container mx-auto max-w-2xl p-6">
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Key className="h-5 w-5" />
            User Configuration
          </CardTitle>
          <CardDescription>Manage your API key for accessing external services</CardDescription>
        </CardHeader>
        <CardContent className="space-y-6">
          <StatusIndicator hasApiKey={hasApiKey} updatedAt={userConfig?.updated_at} />

          {error ? (
            <Alert variant="destructive">
              <AlertDescription>{error}</AlertDescription>
            </Alert>
          ) : null}

          <form className="space-y-4" onSubmit={handleSubmit}>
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
                  onChange={handleApiKeyChange}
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

            <div className="flex gap-2">
              <Button disabled={isProcessing || !apiKey.trim()} type="submit">
                {isUpdating ? (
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
                  disabled={isProcessing}
                  type="button"
                  variant="destructive"
                  onClick={handleDelete}
                >
                  {isDeleting ? (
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

          <InfoSection />
        </CardContent>
      </Card>
    </div>
  )
}
