"use client"

import { memo } from "react"

import { formatDistanceToNow } from "date-fns"
import { FileText, Loader2, Users } from "lucide-react"
import { useTranslations } from "next-intl"

import Link from "next/link"

import { Badge } from "@/components/ui/badge"
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import type { Thesis } from "@/types"

import { AnalysisStatusBadge } from "./analysis-status-badge"
import { ThesisCardActions } from "./thesis-card-actions"

const CONTENT_PREVIEW_LENGTH = 100
const MAX_VISIBLE_KEYWORDS = 3

export interface ThesisCardProps {
  onDelete: (id: string) => void
  onTriggerAnalysis: (id: string) => void
  onViewAnalysis: (id: string) => void
  thesis: Thesis
  // Pre-computed per card (not the shared triggeringThesisId) so that starting
  // an analysis only re-renders the affected card, not the whole list.
  isTriggering: boolean
}

const ThesisCardComponent = ({
  onDelete,
  onTriggerAnalysis,
  onViewAnalysis,
  thesis,
  isTriggering,
}: ThesisCardProps) => {
  const t = useTranslations("home")

  // Filter out empty author/keyword names to avoid rendering blank entries
  const authors: string[] = thesis.authors.filter((a) => a.name.trim() !== "").map((a) => a.name)
  const keywords: string[] = thesis.keywords.filter((k) => k.name.trim() !== "").map((k) => k.name)

  const visibleKeywords = keywords.slice(0, MAX_VISIBLE_KEYWORDS)
  const hiddenKeywords = keywords.slice(MAX_VISIBLE_KEYWORDS)

  const displayTitle = thesis.title !== "" ? thesis.title : t("untitled")

  return (
    <Card className="group relative flex h-full flex-col overflow-hidden rounded-lg transition-colors duration-200 hover:border-foreground/20">
      <div className="absolute right-2 top-2 z-20">
        <ThesisCardActions
          thesis={thesis}
          onDelete={onDelete}
          onTriggerAnalysis={onTriggerAnalysis}
          onViewAnalysis={onViewAnalysis}
        />
      </div>

      {isTriggering ? (
        <div className="absolute inset-0 z-10 flex items-center justify-center bg-background/60">
          <Loader2 className="h-8 w-8 animate-spin text-primary" />
        </div>
      ) : null}

      <CardHeader className="p-4 pb-2">
        <div className="flex items-start gap-3">
          <div className="rounded-md bg-primary/10 p-2">
            <FileText className="h-5 w-5 text-primary" />
          </div>
          <div className="min-w-0 flex-1 pr-8">
            <CardTitle className="line-clamp-2 text-base font-semibold leading-snug">
              {/* Stretched link: the after-overlay makes the whole card clickable
                  while other interactive elements stay above it via z-index */}
              <Link
                aria-label={t("openThesisAria", { title: displayTitle })}
                className="after:absolute after:inset-0 after:rounded-lg focus-visible:outline-none focus-visible:after:ring-2 focus-visible:after:ring-primary/50"
                href={`/thesis/${thesis.id}`}
              >
                {displayTitle}
              </Link>
            </CardTitle>
            <CardDescription className="mt-1 line-clamp-2 text-xs">
              {thesis.content !== ""
                ? thesis.content.replace(/[#*`[\]]/gu, "").substring(0, CONTENT_PREVIEW_LENGTH) +
                  (thesis.content.length > CONTENT_PREVIEW_LENGTH ? "..." : "")
                : t("noContentYet")}
            </CardDescription>
          </div>
        </div>
      </CardHeader>

      <CardContent className="flex flex-1 flex-col gap-2 p-4 pt-1">
        {authors.length > 0 && (
          <div
            className="flex items-center gap-1.5 text-xs text-muted-foreground"
            title={authors.join(", ")}
          >
            <Users aria-label={t("authorsLabel")} className="h-3.5 w-3.5 shrink-0" />
            <span className="truncate">{authors.join(", ")}</span>
          </div>
        )}
        {keywords.length > 0 && (
          <div aria-label={t("keywordsLabel")} className="flex flex-wrap items-center gap-1.5">
            {visibleKeywords.map((keyword) => (
              <Badge
                key={keyword}
                className="px-2 py-0.5 text-xs font-normal text-muted-foreground"
                title={keyword}
                variant="secondary"
              >
                {keyword}
              </Badge>
            ))}
            {hiddenKeywords.length > 0 && (
              <Badge
                className="px-2 py-0.5 text-xs font-normal text-muted-foreground"
                title={hiddenKeywords.join(", ")}
                variant="outline"
              >
                +{hiddenKeywords.length}
              </Badge>
            )}
          </div>
        )}
      </CardContent>

      <CardFooter className="mt-auto flex items-center justify-between gap-2 border-t bg-muted/30 px-4 py-2.5">
        <span className="min-w-0 truncate text-xs text-muted-foreground">
          {t("updatedTimeAgo", {
            timeAgo: formatDistanceToNow(new Date(thesis.updated_at ?? new Date()), {
              addSuffix: true,
            }),
          })}
        </span>
        <div className="relative z-[5] shrink-0">
          <AnalysisStatusBadge
            isTriggering={isTriggering}
            reviewTask={thesis.review_task}
            thesisId={thesis.id}
            onTriggerAnalysis={onTriggerAnalysis}
            onViewAnalysis={onViewAnalysis}
          />
        </div>
      </CardFooter>
    </Card>
  )
}

export const ThesisCard = memo(ThesisCardComponent)
