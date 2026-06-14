"use client"

import { RefreshCw } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import { Spinner } from "@/components/ui/spinner"

interface FetchModelsButtonProps {
  disabled: boolean
  isListingModels: boolean
  onFetchModels: () => void
}

export const FetchModelsButton = ({
  disabled,
  isListingModels,
  onFetchModels,
}: FetchModelsButtonProps) => {
  const t = useTranslations("settings.provider")

  return (
    <Button disabled={disabled} type="button" variant="outline" onClick={onFetchModels}>
      {isListingModels ? <Spinner /> : <RefreshCw />}
      {isListingModels ? t("fetching") : t("fetchModels")}
    </Button>
  )
}
