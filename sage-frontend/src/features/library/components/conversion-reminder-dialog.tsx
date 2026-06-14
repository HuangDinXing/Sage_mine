"use client"

import { useTranslations } from "next-intl"

import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"

interface ConversionReminderDialogProps {
  open: boolean
  countdown: number
  onOpenChange: (open: boolean) => void
}

// Shown after a successful upload to remind the user that conversion runs in the
// background. The confirm button stays disabled until the countdown elapses.
export const ConversionReminderDialog = ({
  open,
  countdown,
  onOpenChange,
}: ConversionReminderDialogProps) => {
  const t = useTranslations("home")

  return (
    <AlertDialog open={open} onOpenChange={onOpenChange}>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>{t("conversionReminderTitle")}</AlertDialogTitle>
          <AlertDialogDescription>
            {t("conversionReminderLine1")}
            <br />
            {t("conversionReminderLine2")}
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogAction
            disabled={countdown > 0}
            onClick={() => {
              onOpenChange(false)
            }}
          >
            {countdown > 0 ? t("gotItCountdown", { countdown }) : t("gotIt")}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
