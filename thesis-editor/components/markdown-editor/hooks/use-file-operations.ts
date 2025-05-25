"use client"

import { useCallback } from "react"

import type { FileImportResult } from "../types"

interface UseFileOperationsProps {
  fileInputRef: React.RefObject<HTMLInputElement | null>
  updateContent: (content: string) => void
}

export function useFileOperations({ fileInputRef, updateContent }: UseFileOperationsProps) {
  const handleImport = useCallback(() => {
    fileInputRef.current?.click()
  }, [fileInputRef])

  const handleFileImport = useCallback(
    async (e: React.ChangeEvent<HTMLInputElement>): Promise<FileImportResult> => {
      const file = e.target.files?.[0]
      if (!file) {
        return { success: false, error: "No file selected" }
      }

      try {
        const content = await readFileAsync(file)
        updateContent(content)

        // Reset file input
        if (fileInputRef.current) {
          fileInputRef.current.value = ""
        }

        return { success: true, content }
      } catch (error) {
        return {
          success: false,
          error: error instanceof Error ? error.message : "Unknown error occurred",
        }
      }
    },
    [fileInputRef, updateContent]
  )

  const readFileAsync = async (file: File): Promise<string> =>
    await new Promise<string>((resolve, reject) => {
      const reader = new FileReader()
      reader.onload = event => {
        const result = event.target?.result
        if (typeof result === "string") {
          resolve(result)
        } else {
          reject(new Error("Failed to read file as text"))
        }
      }
      reader.onerror = () => reject(new Error("Failed to read file"))
      reader.readAsText(file)
    })

  return {
    handleImport,
    handleFileImport,
  }
}
