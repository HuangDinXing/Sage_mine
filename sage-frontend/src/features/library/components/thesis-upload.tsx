"use client"

import { useEffect, useRef, useState } from "react"

import { FileText, Upload, X } from "lucide-react"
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
import { Progress } from "@/components/ui/progress"
import { useThesisApi } from "@/features/thesis-editor"
import { useToast } from "@/hooks/use-toast"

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
  const [isDragOver, setIsDragOver] = useState(false)
  const fileInputRef = useRef<HTMLInputElement>(null)
  const { uploadThesis, isUploadLoading, uploadProgress } = useThesisApi()
  const { toast } = useToast()

  useEffect(() => {
    if (!showReminder) return
    setCountdown(5)
    const interval = setInterval(() => {
      setCountdown((prev) => {
        if (prev <= 1) {
          clearInterval(interval)
          return 0
        }
        return prev - 1
      })
    }, 1000)
    return () => clearInterval(interval)
  }, [showReminder])

  const acceptedTypes = [".docx", ".pdf"]
  const maxSizeInMB = 50
  const BYTES_PER_KB = 1024
  const BYTES_PER_MB = BYTES_PER_KB * BYTES_PER_KB

  const validateFile = (file: File): string | null => {
    const fileExtension = `.${file.name.split(".").pop()?.toLowerCase()}`

    if (!acceptedTypes.includes(fileExtension)) {
      return tToasts("invalidFileType", { types: acceptedTypes.join(", ") })
    }

    const maxSizeInBytes = maxSizeInMB * BYTES_PER_MB
    if (file.size > maxSizeInBytes) {
      return tToasts("fileTooLarge", { maxSize: maxSizeInMB })
    }

    return null
  }

  const handleFileSelect = (file: File) => {
    const error = validateFile(file)
    if (error) {
      toast({
        title: tToasts("invalidFileTitle"),
        description: error,
        variant: "destructive",
      })
      return
    }
    setSelectedFile(file)
  }

  const handleFileInputChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (file) {
      handleFileSelect(file)
    }
  }

  const handleDragOver = (event: React.DragEvent) => {
    event.preventDefault()
    setIsDragOver(true)
  }

  const handleDragLeave = (event: React.DragEvent) => {
    event.preventDefault()
    setIsDragOver(false)
  }

  const handleDrop = (event: React.DragEvent) => {
    event.preventDefault()
    setIsDragOver(false)

    const file = event.dataTransfer.files[0]
    handleFileSelect(file)
  }

  const handleUpload = async () => {
    if (!selectedFile) return

    const success = await uploadThesis(selectedFile)

    if (success) {
      setOpen(false)
      setSelectedFile(null)
      if (fileInputRef.current) {
        fileInputRef.current.value = ""
      }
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
    if (fileInputRef.current) {
      fileInputRef.current.value = ""
    }
  }

  const formatFileSize = (bytes: number): string => {
    if (bytes < BYTES_PER_MB) {
      return `${(bytes / BYTES_PER_KB).toFixed(1)} KB`
    }
    return `${(bytes / BYTES_PER_MB).toFixed(1)} MB`
  }

  const getDropZoneClassName = (): string => {
    if (isDragOver) {
      return "border-primary bg-primary/5"
    }
    if (selectedFile) {
      return "border-green-300 bg-green-50 dark:bg-green-950/20"
    }
    return "border-muted-foreground/25 hover:border-muted-foreground/50"
  }

  const defaultTrigger = (
    <Button className="gap-2" variant="outline">
      <Upload className="h-4 w-4" />
      {t("uploadThesis")}
    </Button>
  )

  return (
    <>
      <AlertDialog open={showReminder} onOpenChange={setShowReminder}>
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
            <AlertDialogAction disabled={countdown > 0} onClick={() => setShowReminder(false)}>
              {countdown > 0 ? t("gotItCountdown", { countdown }) : t("gotIt")}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogTrigger asChild>{trigger ?? defaultTrigger}</DialogTrigger>
        <DialogContent className="sm:max-w-md">
          <DialogHeader>
            <DialogTitle>{t("uploadDialogTitle")}</DialogTitle>
            <DialogDescription>
              {t("uploadDialogDescription", { maxSize: maxSizeInMB })}
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-4">
            {/* File Drop Zone */}
            <div
              className={`relative rounded-lg border-2 border-dashed p-6 text-center transition-colors ${getDropZoneClassName()}`}
              role="button"
              tabIndex={0}
              onDragLeave={handleDragLeave}
              onDragOver={handleDragOver}
              onDrop={handleDrop}
              onKeyDown={(e) => {
                if (e.key === "Enter" || e.key === " ") {
                  e.preventDefault()
                  fileInputRef.current?.click()
                }
              }}
            >
              <input
                ref={fileInputRef}
                accept={acceptedTypes.join(",")}
                className="absolute inset-0 h-full w-full cursor-pointer opacity-0"
                disabled={isUploadLoading}
                type="file"
                onChange={handleFileInputChange}
              />

              {selectedFile ? (
                <div className="space-y-2">
                  <div className="flex items-center justify-center">
                    <FileText className="h-12 w-12 text-green-600" />
                  </div>
                  <div className="space-y-1">
                    <p className="text-sm font-medium">{selectedFile.name}</p>
                    <p className="text-xs text-muted-foreground">
                      {formatFileSize(selectedFile.size)}
                    </p>
                  </div>
                  <Button
                    className="h-6 w-6 p-0"
                    size="sm"
                    variant="ghost"
                    onClick={(e) => {
                      e.stopPropagation()
                      setSelectedFile(null)
                      if (fileInputRef.current) {
                        fileInputRef.current.value = ""
                      }
                    }}
                  >
                    <X className="h-3 w-3" />
                  </Button>
                </div>
              ) : (
                <div className="space-y-2">
                  <div className="flex items-center justify-center">
                    <Upload className="h-12 w-12 text-muted-foreground" />
                  </div>
                  <div className="space-y-1">
                    <p className="text-sm font-medium">
                      {isDragOver ? t("dropFileHere") : t("chooseFile")}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {t("supportedFiles", { maxSize: maxSizeInMB })}
                    </p>
                  </div>
                </div>
              )}
            </div>

            {/* Progress Bar */}
            {isUploadLoading ? (
              <div className="space-y-2">
                <div className="flex items-center justify-between text-sm">
                  <span>{t("uploading")}</span>
                  {uploadProgress ? (
                    <span>{uploadProgress.percentage}%</span>
                  ) : (
                    <span>{t("processingFile")}</span>
                  )}
                </div>
                <Progress className="w-full" value={uploadProgress?.percentage ?? 0} />
                {uploadProgress ? (
                  <div className="text-xs text-muted-foreground">
                    {t("uploadedOfTotal", {
                      loaded: formatFileSize(uploadProgress.loaded),
                      total: formatFileSize(uploadProgress.total),
                    })}
                  </div>
                ) : null}
              </div>
            ) : null}
          </div>

          <DialogFooter className="gap-2">
            <Button disabled={isUploadLoading} variant="outline" onClick={handleCancel}>
              {tCommon("cancel")}
            </Button>
            <Button
              className="gap-2"
              disabled={!selectedFile || isUploadLoading}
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
