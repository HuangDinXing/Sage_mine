"use client"

import { useEffect, useRef, useState } from "react"

import { Upload } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { useToast } from "@/hooks/use-toast"

import { useThesisCollection } from "../hooks/use-thesis-collection"

import { ConversionReminderDialog } from "./conversion-reminder-dialog"
import { UploadDropzone } from "./upload-dropzone"

const ACCEPTED_TYPES = [".docx", ".pdf"]
const MAX_SIZE_IN_MB = 50
const BYTES_PER_KB = 1024
const BYTES_PER_MB = BYTES_PER_KB * BYTES_PER_KB
const COUNTDOWN_SECONDS = 5
const COUNTDOWN_INTERVAL_MS = 1000

interface ThesisUploadProps {
  trigger?: React.ReactNode
}

export function ThesisUpload({ trigger }: ThesisUploadProps) {
  const t = useTranslations("home")
  const tCommon = useTranslations("common")
  const tToasts = useTranslations("toasts")
  const [open, setOpen] = useState(false)
  const [showReminder, setShowReminder] = useState(false)
  const [countdown, setCountdown] = useState(0)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const { uploadThesis, isUploadLoading, uploadProgress } = useThesisCollection()
  const { toast } = useToast()

  // The countdown is seeded when the reminder opens (see handleUpload), so the
  // effect only has to run the per-second tick — no setState in its body.
  useEffect(() => {
    if (!showReminder) return undefined
    const interval = setInterval(() => {
      setCountdown((prev) => (prev <= 1 ? 0 : prev - 1))
    }, COUNTDOWN_INTERVAL_MS)
    return () => {
      clearInterval(interval)
    }
  }, [showReminder])

  const validateFile = (file: File): string | null => {
    const fileExtension = `.${file.name.split(".").pop()?.toLowerCase()}`

    if (!ACCEPTED_TYPES.includes(fileExtension)) {
      return tToasts("invalidFileType", { types: ACCEPTED_TYPES.join(", ") })
    }

    const maxSizeInBytes = MAX_SIZE_IN_MB * BYTES_PER_MB
    if (file.size > maxSizeInBytes) {
      return tToasts("fileTooLarge", { maxSize: MAX_SIZE_IN_MB })
    }

    return null
  }

  const handleFileSelect = (file: File) => {
    const error = validateFile(file)
    if (error !== null) {
      toast({
        title: tToasts("invalidFileTitle"),
        description: error,
        variant: "destructive",
      })
      return
    }
    setSelectedFile(file)
  }

  const resetFileInput = () => {
    if (fileInputRef.current !== null) {
      fileInputRef.current.value = ""
    }
  }

  const handleUpload = async () => {
    if (selectedFile === null) return

    const success = await uploadThesis(selectedFile)

    if (success) {
      setOpen(false)
      setSelectedFile(null)
      resetFileInput()
      setCountdown(COUNTDOWN_SECONDS)
      setShowReminder(true)
    } else {
      toast({
        title: tToasts("uploadFailedTitle"),
        description: tToasts("uploadFailedDescription"),
        variant: "destructive",
      })
    }
  }

  const handleCancel = () => {
    setOpen(false)
    setShowReminder(false)
    setSelectedFile(null)
    resetFileInput()
  }

  const defaultTrigger = (
    <Button className="gap-2" variant="outline">
      <Upload className="h-4 w-4" />
      {t("uploadThesis")}
    </Button>
  )

  return (
    <>
      <ConversionReminderDialog
        countdown={countdown}
        open={showReminder}
        onOpenChange={setShowReminder}
      />
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogTrigger asChild>{trigger ?? defaultTrigger}</DialogTrigger>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>{t("uploadDialogTitle")}</DialogTitle>
            <DialogDescription>
              {t("uploadDialogDescription", { maxSize: MAX_SIZE_IN_MB })}
            </DialogDescription>
          </DialogHeader>

          <UploadDropzone
            acceptedTypes={ACCEPTED_TYPES}
            fileInputRef={fileInputRef}
            isUploadLoading={isUploadLoading}
            maxSizeInMB={MAX_SIZE_IN_MB}
            selectedFile={selectedFile}
            uploadProgress={uploadProgress}
            onFileSelected={handleFileSelect}
            onClearFile={() => {
              setSelectedFile(null)
              resetFileInput()
            }}
          />

          <DialogFooter className="gap-2">
            <Button disabled={isUploadLoading} variant="outline" onClick={handleCancel}>
              {tCommon("cancel")}
            </Button>
            <Button
              className="gap-2"
              disabled={selectedFile === null || isUploadLoading}
              onClick={handleUpload}
            >
              {isUploadLoading ? (
                <>
                  <div className="h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent" />
                  {t("uploading")}
                </>
              ) : (
                <>
                  <Upload className="h-4 w-4" />
                  {t("upload")}
                </>
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </>
  )
}
