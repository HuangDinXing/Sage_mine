"use client"

import { useState } from "react"
import type { ChangeEvent, DragEvent, RefObject } from "react"

import { FileText, Upload, X } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import { Progress } from "@/components/ui/progress"
import type { FileUploadProgress } from "@/lib/api/client"

const BYTES_PER_KB = 1024
const BYTES_PER_MB = BYTES_PER_KB * BYTES_PER_KB

const formatFileSize = (bytes: number): string => {
  if (bytes < BYTES_PER_MB) {
    return `${(bytes / BYTES_PER_KB).toFixed(1)} KB`
  }
  return `${(bytes / BYTES_PER_MB).toFixed(1)} MB`
}

const getDropZoneClassName = (isDragOver: boolean, hasFile: boolean): string => {
  if (isDragOver) {
    return "border-primary bg-primary/5"
  }
  if (hasFile) {
    return "border-green-300 bg-green-50 dark:bg-green-950/20"
  }
  return "border-muted-foreground/25 hover:border-muted-foreground/50"
}

interface UploadDropzoneProps {
  selectedFile: File | null
  isUploadLoading: boolean
  uploadProgress: FileUploadProgress | null
  maxSizeInMB: number
  acceptedTypes: string[]
  fileInputRef: RefObject<HTMLInputElement | null>
  onFileSelected: (file: File) => void
  onClearFile: () => void
}

// Self-contained drag-and-drop file picker: owns the drag-over visual state and
// reports a chosen file via onFileSelected. Validation and upload live in the
// parent ThesisUpload.
export const UploadDropzone = ({
  selectedFile,
  isUploadLoading,
  uploadProgress,
  maxSizeInMB,
  acceptedTypes,
  fileInputRef,
  onFileSelected,
  onClearFile,
}: UploadDropzoneProps) => {
  const t = useTranslations("home")
  const [isDragOver, setIsDragOver] = useState(false)

  const handleFileInputChange = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (file !== undefined) {
      onFileSelected(file)
    }
  }

  const handleDragOver = (event: DragEvent) => {
    event.preventDefault()
    setIsDragOver(true)
  }

  const handleDragLeave = (event: DragEvent) => {
    event.preventDefault()
    setIsDragOver(false)
  }

  const handleDrop = (event: DragEvent) => {
    event.preventDefault()
    setIsDragOver(false)
    const file = event.dataTransfer.files.item(0)
    if (file !== null) {
      onFileSelected(file)
    }
  }

  return (
    <div className="space-y-4">
      <div
        role="button"
        tabIndex={0}
        className={`relative rounded-lg border-2 border-dashed p-6 text-center transition-colors ${getDropZoneClassName(
          isDragOver,
          selectedFile !== null
        )}`}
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

        {selectedFile !== null ? (
          <div className="space-y-2">
            <div className="flex items-center justify-center">
              <FileText className="h-12 w-12 text-green-600" />
            </div>
            <div className="space-y-1">
              <p className="text-sm font-medium">{selectedFile.name}</p>
              <p className="text-xs text-muted-foreground">{formatFileSize(selectedFile.size)}</p>
            </div>
            <Button
              className="h-6 w-6 p-0"
              size="sm"
              variant="ghost"
              onClick={(e) => {
                e.stopPropagation()
                onClearFile()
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

      {isUploadLoading ? (
        <div className="space-y-2">
          <div className="flex items-center justify-between text-sm">
            <span>{t("uploading")}</span>
            {uploadProgress !== null ? (
              <span>{uploadProgress.percentage}%</span>
            ) : (
              <span>{t("processingFile")}</span>
            )}
          </div>
          <Progress className="w-full" value={uploadProgress?.percentage ?? 0} />
          {uploadProgress !== null ? (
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
  )
}
