import { Loader2, Save } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"

export const SaveButton = ({
  disabled,
  isSaving,
  onClick,
}: {
  disabled: boolean
  isSaving: boolean
  onClick: () => void
}) => {
  const t = useTranslations("settings.shared")
  const tCommon = useTranslations("common")

  return (
    <Button disabled={disabled} onClick={onClick}>
      {isSaving ? (
        <>
          <Loader2 className="mr-2 h-4 w-4 animate-spin" />
          {tCommon("saving")}
        </>
      ) : (
        <>
          <Save className="mr-2 h-4 w-4" />
          {t("saveConfigurationButton")}
        </>
      )}
    </Button>
  )
}
