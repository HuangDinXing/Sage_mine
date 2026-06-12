"use client"

import type { ReactNode } from "react"

import { AlertTriangle } from "lucide-react"
import { useTranslations } from "next-intl"

import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion"
import { Badge } from "@/components/ui/badge"

interface MetadataSectionProps {
  value: string
  title: string
  children: ReactNode
  errorCount?: number
}

export const MetadataSection = ({
  value,
  title,
  children,
  errorCount = 0,
}: MetadataSectionProps) => {
  const t = useTranslations("thesisEditor.metadata")

  return (
    <Accordion collapsible defaultValue={value} type="single">
      <AccordionItem value={value}>
        <div className="flex items-center justify-between">
          <AccordionTrigger className="flex-1">
            <div className="flex items-center gap-2">
              {title}
              {errorCount > 0 && (
                <Badge className="ml-2" variant="destructive">
                  <AlertTriangle className="mr-1 h-3 w-3" />
                  {t("errorCount", { count: errorCount })}
                </Badge>
              )}
            </div>
          </AccordionTrigger>
          {/* TODO: AI Metadata generator */}
        </div>
        <AccordionContent>
          <div className="space-y-4">{children}</div>
        </AccordionContent>
      </AccordionItem>
    </Accordion>
  )
}
