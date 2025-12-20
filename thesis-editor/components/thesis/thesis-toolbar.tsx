"use client"

import { Plus, Upload } from "lucide-react"

import { AuthButton } from "@/components/auth/auth-button"
import { ThemeToggle } from "@/components/theme/theme-toggle"
import { Button } from "@/components/ui/button"

import { ThesisUpload } from "./thesis-upload"

export interface ThesisToolbarProps {
  isCreateLoading?: boolean
  onCreate?: () => void
}

export default function ThesisToolbar({ isCreateLoading = false, onCreate }: ThesisToolbarProps) {
  const uploadTrigger = (
    <Button className="w-full gap-2 sm:w-auto" size="default" variant="outline">
      <Upload className="h-4 w-4" />
      <span className="inline">Upload</span>
    </Button>
  )

  return (
    <div className="flex w-full flex-wrap items-center justify-between gap-2">
      <div className="flex flex-wrap items-center gap-2">
        <ThesisUpload trigger={uploadTrigger} />
        <Button
          className="w-full gap-2 sm:w-auto"
          disabled={isCreateLoading}
          size="lg"
          onClick={onCreate}
        >
          <Plus className="h-4 w-4" />
          <span className="inline">{isCreateLoading ? "Creating..." : "New"}</span>
        </Button>
      </div>

      <div className="flex items-center gap-2">
        <ThemeToggle />
        <AuthButton />
      </div>
    </div>
  )
}
