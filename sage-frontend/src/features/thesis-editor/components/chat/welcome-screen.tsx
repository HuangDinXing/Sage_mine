"use client"

import { Loader2, MessageSquare, Plus } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"

interface WelcomeScreenProps {
  onStartConversation: () => void
  isLoading: boolean
}

export const WelcomeScreen = ({ onStartConversation, isLoading }: WelcomeScreenProps) => {
  const t = useTranslations("thesisEditor.chat")

  return (
    <div className="flex h-full items-center justify-center">
      <div className="flex flex-col items-center justify-center py-12 text-center">
        <MessageSquare className="mb-6 h-16 w-16 text-muted-foreground" />
        <h3 className="mb-2 text-xl font-semibold">{t("welcomeTitle")}</h3>
        <p className="mb-6 max-w-md text-sm text-muted-foreground">{t("welcomeDescription")}</p>
        <Button className="mb-4" disabled={isLoading} onClick={onStartConversation}>
          {isLoading ? (
            <>
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              {t("creatingConversation")}
            </>
          ) : (
            <>
              <Plus className="mr-2 h-4 w-4" />
              {t("startNewConversation")}
            </>
          )}
        </Button>
      </div>
    </div>
  )
}
