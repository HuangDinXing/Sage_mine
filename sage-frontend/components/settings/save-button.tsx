import { Loader2, Save } from "lucide-react"

import { Button } from "@/components/ui/button"

export const SaveButton = ({
  disabled,
  isSaving,
  onClick,
}: {
  disabled: boolean
  isSaving: boolean
  onClick: () => void
}) => (
  <Button className="w-full" disabled={disabled} onClick={onClick}>
    {isSaving ? (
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
)
