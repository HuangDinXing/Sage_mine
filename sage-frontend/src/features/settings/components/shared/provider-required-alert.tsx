import { AlertCircle } from "lucide-react"
import { useTranslations } from "next-intl"

import Link from "next/link"

import { Alert, AlertDescription } from "@/components/ui/alert"

// Hoisted so it isn't re-created on every render (no-unstable-nested-components).
const renderProviderLink = (chunks: React.ReactNode) => (
  <Link className="underline" href="/settings/provider">
    {chunks}
  </Link>
)

export const ProviderRequiredAlert = () => {
  const t = useTranslations("settings.shared")

  return (
    <Alert>
      <AlertCircle className="h-4 w-4" />
      <AlertDescription>
        {t.rich("providerRequiredAlert", { link: renderProviderLink })}
      </AlertDescription>
    </Alert>
  )
}
