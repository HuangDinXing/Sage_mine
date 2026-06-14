"use client"

import { useState } from "react"

import { Loader2, Send } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import { Textarea } from "@/components/ui/textarea"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"
import { TaskStatus } from "@/features/thesis-editor/lib/chat/sse-client"

interface ChatComposerProps {
  canSendMessage: boolean
  taskStatus: TaskStatus | null
  onSend: (text: string) => void
}

const isAgentBusy = (taskStatus: TaskStatus | null): boolean =>
  taskStatus === TaskStatus.PENDING || taskStatus === TaskStatus.RUNNING

const tooltipKey = (taskStatus: TaskStatus | null): string => {
  switch (taskStatus) {
    case TaskStatus.PENDING:
      return "preparing"
    case TaskStatus.RUNNING:
      return "aiThinking"
    case TaskStatus.FAILED:
      return "taskFailedTooltip"
    case TaskStatus.COMPLETED:
    case null:
    default:
      return "sendMessage"
  }
}

export const ChatComposer = ({ canSendMessage, taskStatus, onSend }: ChatComposerProps) => {
  const t = useTranslations("thesisEditor.chat")
  const [input, setInput] = useState("")
  const isDisabled = !canSendMessage || input.trim() === ""

  const submit = (): void => {
    if (isDisabled) return
    onSend(input)
    setInput("")
  }

  return (
    <div className="border-t p-4">
      <form
        className="flex gap-2"
        onSubmit={(e) => {
          e.preventDefault()
          submit()
        }}
      >
        <Textarea
          className="max-h-[120px] min-h-[40px] flex-1"
          placeholder={t("askThesisPlaceholder")}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault()
              submit()
            }
          }}
        />
        <TooltipProvider>
          <Tooltip>
            <TooltipTrigger asChild>
              <Button disabled={isDisabled} size="icon" type="submit">
                {isAgentBusy(taskStatus) ? (
                  <Loader2 className="h-4 w-4 animate-spin" />
                ) : (
                  <Send className="h-4 w-4" />
                )}
                <span className="sr-only">{t("sendMessage")}</span>
              </Button>
            </TooltipTrigger>
            <TooltipContent>
              <p>{t(tooltipKey(taskStatus))}</p>
            </TooltipContent>
          </Tooltip>
        </TooltipProvider>
      </form>
    </div>
  )
}
