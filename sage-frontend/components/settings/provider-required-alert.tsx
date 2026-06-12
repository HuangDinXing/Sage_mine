import { AlertCircle } from "lucide-react"

import Link from "next/link"

import { Alert, AlertDescription } from "@/components/ui/alert"

export const ProviderRequiredAlert = () => (
  <Alert>
    <AlertCircle className="h-4 w-4" />
    <AlertDescription>
      Configure your{" "}
      <Link className="underline" href="/settings/provider">
        LLM provider
      </Link>{" "}
      first to enable saving.
    </AlertDescription>
  </Alert>
)
