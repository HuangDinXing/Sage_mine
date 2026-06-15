"use client"

import { Loader2, Save } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import type {
  SaveDiagramForm,
  SaveDiagramFormData,
} from "@/features/thesis-editor/hooks/markdown/use-save-diagram"

interface SaveDiagramDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
  isCreateLoading: boolean
  onSubmit: (data: SaveDiagramFormData) => Promise<void>
  onClose: () => void
  form: SaveDiagramForm
}

export const SaveDiagramDialog = ({
  open,
  onOpenChange,
  isCreateLoading,
  onSubmit,
  onClose,
  form,
}: SaveDiagramDialogProps) => {
  const t = useTranslations("thesisEditor.shared")
  const tCommon = useTranslations("common")
  const altError = form.formState.errors.alt

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle>{t("saveDiagram")}</DialogTitle>
          <DialogDescription>{t("saveDiagramDescription")}</DialogDescription>
        </DialogHeader>
        <form className="space-y-4 py-4" onSubmit={form.handleSubmit(onSubmit)}>
          <div className="space-y-2">
            <Label htmlFor="save-alt">{t("altTextLabel")}</Label>
            <Input
              id="save-alt"
              placeholder={t("diagramAltPlaceholder")}
              {...form.register("alt")}
              className={altError != null ? "border-red-500 focus:border-red-500" : ""}
            />
            {altError != null ? <p className="text-sm text-red-500">{altError.message}</p> : null}
          </div>
          <div className="mt-4 flex justify-end gap-2">
            <Button disabled={isCreateLoading} type="button" variant="outline" onClick={onClose}>
              {tCommon("cancel")}
            </Button>
            <Button disabled={!form.formState.isValid || isCreateLoading} type="submit">
              {isCreateLoading ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  {tCommon("saving")}
                </>
              ) : (
                <>
                  <Save className="mr-2 h-4 w-4" />
                  {t("saveDiagram")}
                </>
              )}
            </Button>
          </div>
        </form>
      </DialogContent>
    </Dialog>
  )
}
