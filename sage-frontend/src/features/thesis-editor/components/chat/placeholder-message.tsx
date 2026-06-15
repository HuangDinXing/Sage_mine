"use client"

import { AlertCircle, Loader2 } from "lucide-react"
import { useTranslations } from "next-intl"

import { TaskStatus } from "@/features/thesis-editor/lib/chat/sse-client"
import { cn } from "@/lib/utils"

interface Placeholder {
  message: string
  icon: React.ReactNode
  className: string
}

// Shown at the bottom of the message log while the agent is preparing or
// thinking, or after a failed response.
export const PlaceholderMessage = ({ taskStatus }: { taskStatus: TaskStatus | null }) => {
  const t = useTranslations("thesisEditor.chat")

  const placeholder = ((): Placeholder | null => {
    switch (taskStatus) {
      case TaskStatus.PENDING:
        return {
          message: t("preparing"),
          icon: <Loader2 className="h-4 w-4 animate-spin" />,
          className: "text-muted-foreground",
        }
      case TaskStatus.RUNNING:
        return {
          message: t("aiThinking"),
          icon: <Loader2 className="h-4 w-4 animate-spin" />,
          className: "text-muted-foreground",
        }
      case TaskStatus.FAILED:
        return {
          message: t("responseFailed"),
          icon: <AlertCircle className="h-4 w-4 text-destructive" />,
          className: "text-destructive",
        }
      case TaskStatus.COMPLETED:
      case null:
      default:
        return null
    }
  })()

  if (placeholder === null) return null

  return (
    <div className="flex justify-start">
      <div className="max-w-[80%] px-4 py-3">
        <div className="flex items-center space-x-2">
          {placeholder.icon}
          <p className={cn("text-sm", placeholder.className)}>{placeholder.message}</p>
        </div>
      </div>
    </div>
  )
}
