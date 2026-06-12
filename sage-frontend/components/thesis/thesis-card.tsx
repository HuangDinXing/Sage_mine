"use client"

import React from "react"

import { formatDistanceToNow } from "date-fns"
import { FileText, Loader2 } from "lucide-react"
import { useTranslations } from "next-intl"

import Link from "next/link"
import { useRouter } from "next/navigation"

import { Badge } from "@/components/ui/badge"
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { cn } from "@/lib/utils"
import type { Thesis } from "@/types"

import AnalysisStatusBadge from "./analysis-status-badge"
import ThesisCardActions from "./thesis-card-actions"

const CONTENT_PREVIEW_LENGTH = 100

export interface ThesisCardProps {
  onDelete: (id: string) => void
  onTriggerAnalysis: (id: string) => void
  onViewAnalysis: (id: string) => void
  thesis: Thesis
  triggeringThesisId: string | null
}

function MetaBadgeList({ label, items }: { label: string; items: string[] }) {
  if (items.length === 0) {
    return null
  }

  const names = items.join(", ")

  return (
    <div className="space-y-1.5">
      <p className="text-xs font-medium text-muted-foreground">{label}</p>
      <div aria-label={`${label}: ${names}`} className="flex flex-wrap items-center gap-2">
        {items.map(item => (
          <Badge
            key={item}
            className="text-xs text-muted-foreground"
            title={item}
            variant="secondary"
          >
            {item}
          </Badge>
        ))}
      </div>
    </div>
  )
}

export const ThesisCard = ({
  onDelete,
  onTriggerAnalysis,
  onViewAnalysis,
  thesis,
  triggeringThesisId,
}: ThesisCardProps) => {
  const t = useTranslations("home")
  const router = useRouter()

  const handleKeyDown = (e: React.KeyboardEvent<HTMLElement>) => {
    // Don't trigger when focus is on interactive elements
    const { target } = e
    if (!(target instanceof HTMLElement)) return
    const tagName = target.tagName.toLowerCase()
    const interactive =
      tagName === "button" ||
      tagName === "input" ||
      tagName === "a" ||
      target.getAttribute("role") === "button"
    if (interactive) return

    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault()
      router.push(`/thesis/${thesis.id}`)
    }
  }

  // Filter out empty author/keyword names to avoid rendering blank badges
  const authors: string[] = thesis.authors.filter(a => a.name.trim() !== "").map(a => a.name)
  const keywords: string[] = thesis.keywords.filter(k => k.name.trim() !== "").map(k => k.name)

  return (
    <Card
      className="group relative flex h-full min-h-[220px] flex-col overflow-hidden rounded-lg transition-transform duration-200 hover:-translate-y-0.5 hover:shadow-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-primary/50"
      tabIndex={0}
      onKeyDown={handleKeyDown}
    >
      <div className="absolute right-3 top-3 z-20 opacity-0 transition-opacity group-hover:opacity-100">
        <ThesisCardActions
          thesis={thesis}
          onDelete={onDelete}
          onTriggerAnalysis={onTriggerAnalysis}
          onViewAnalysis={onViewAnalysis}
        />
      </div>

      {triggeringThesisId === thesis.id && (
        <div className="absolute inset-0 z-10 flex items-center justify-center bg-background/60">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
        </div>
      )}

      <Link
        aria-label={t("openThesisAria", { title: thesis.title || t("untitled") })}
        className="flex flex-1 flex-col"
        href={`/thesis/${thesis.id}`}
      >
        <CardHeader>
          <div className="flex items-start gap-3">
            <div className="rounded-lg bg-primary/10 p-2">
              <FileText className="h-6 w-6 text-primary" />
            </div>
            <div className="min-w-0 flex-1 pr-10">
              <CardTitle className="line-clamp-2 text-lg leading-tight md:text-xl">
                {thesis.title || t("untitled")}
              </CardTitle>
              <CardDescription className="mt-1 line-clamp-2 text-xs">
                {thesis.content
                  ? thesis.content.replace(/[#*`[\]]/gu, "").substring(0, CONTENT_PREVIEW_LENGTH) +
                    (thesis.content.length > CONTENT_PREVIEW_LENGTH ? "..." : "")
                  : t("noContentYet")}
              </CardDescription>
            </div>
          </div>
        </CardHeader>

        <CardContent className="flex flex-1 flex-col justify-between space-y-3 pt-0">
          <MetaBadgeList items={authors} label={t("authorsLabel")} />

          <MetaBadgeList items={keywords} label={t("keywordsLabel")} />
        </CardContent>
      </Link>

      <CardFooter
        className={cn(
          "mt-auto flex flex-col sm:flex-row items-start sm:items-center justify-between gap-2 bg-background"
        )}
      >
        <div className="flex min-w-0 items-center gap-2 text-xs text-muted-foreground">
          <span className="min-w-0 truncate">
            {t("updatedTimeAgo", {
              timeAgo: formatDistanceToNow(new Date(thesis.updated_at ?? new Date()), {
                addSuffix: true,
              }),
            })}
          </span>
        </div>
        <div className="flex-shrink-0">
          <AnalysisStatusBadge
            reviewTask={thesis.review_task}
            thesisId={thesis.id}
            triggeringThesisId={triggeringThesisId}
            onTriggerAnalysis={onTriggerAnalysis}
            onViewAnalysis={onViewAnalysis}
          />
        </div>
      </CardFooter>
    </Card>
  )
}

export default React.memo(ThesisCard)
