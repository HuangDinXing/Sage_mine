import React, { useMemo } from "react"

import { AlertCircle, Bot, Brain, FlaskConical, GraduationCap, Search } from "lucide-react"
import { useTranslations } from "next-intl"

import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent } from "@/components/ui/card"
import { Separator } from "@/components/ui/separator"
import type { MistakeSource, ThesisMistake } from "@/types/review"

import { truncateText } from "./review-utils"

const EXPLANATION_PREVIEW_LENGTH = 100

const getMistakeKey = (mistake: ThesisMistake, index: number): string =>
  `${mistake.rule_type}-${mistake.location}-${index}`

const SOURCE_CONFIG: Record<
  MistakeSource,
  { labelKey: string; icon: React.ReactNode; className: string }
> = {
  agent: {
    labelKey: "sourceAgent",
    icon: <Bot className="h-3 w-3" />,
    className:
      "border-blue-200 bg-blue-50 text-blue-700 dark:border-blue-800 dark:bg-blue-950 dark:text-blue-300",
  },
  agent_exp: {
    labelKey: "sourceAgentExp",
    icon: <FlaskConical className="h-3 w-3" />,
    className:
      "border-teal-200 bg-teal-50 text-teal-700 dark:border-teal-800 dark:bg-teal-950 dark:text-teal-300",
  },
  pure_llm: {
    labelKey: "sourceLlm",
    icon: <Brain className="h-3 w-3" />,
    className:
      "border-purple-200 bg-purple-50 text-purple-700 dark:border-purple-800 dark:bg-purple-950 dark:text-purple-300",
  },
  liang_adapted_baseline: {
    labelKey: "sourceLiangAdapted",
    icon: <GraduationCap className="h-3 w-3" />,
    className:
      "border-amber-200 bg-amber-50 text-amber-700 dark:border-amber-800 dark:bg-amber-950 dark:text-amber-300",
  },
}

const SourceBadge = ({ source }: { source: MistakeSource }) => {
  const t = useTranslations("review")
  // eslint-disable-next-line security/detect-object-injection -- source is a typed MistakeSource union
  const config = SOURCE_CONFIG[source]
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium ${config.className}`}
    >
      {config.icon}
      {t(config.labelKey)}
    </span>
  )
}

const MistakeList = ({ mistakes }: { mistakes: ThesisMistake[] }) => {
  const t = useTranslations("review")
  return (
    <Accordion collapsible className="space-y-2" type="single">
      {mistakes.map((mistake, index) => {
        const key = getMistakeKey(mistake, index)
        return (
          <AccordionItem key={key} className="group rounded-lg border bg-card px-4" value={key}>
            <AccordionTrigger className="hover:no-underline">
              <div className="flex w-full items-center justify-between gap-3 text-left">
                <div className="flex flex-col gap-2">
                  <div className="flex items-center gap-2">
                    <Badge className="w-fit truncate text-xs" variant="outline">
                      {mistake.location}
                    </Badge>
                    <SourceBadge source={mistake.source} />
                  </div>
                  <p className="text-sm text-muted-foreground group-data-[state=open]:hidden">
                    {truncateText(mistake.explanation, EXPLANATION_PREVIEW_LENGTH)}
                  </p>
                </div>
              </div>
            </AccordionTrigger>
            <AccordionContent>
              <div className="space-y-4 border-t pt-4">
                <div>
                  <h4 className="mb-2 font-medium text-foreground">{t("explanationLabel")}</h4>
                  <p className="text-sm leading-relaxed text-muted-foreground">
                    {mistake.explanation}
                  </p>
                </div>
                <Separator />
                <div>
                  <h4 className="mb-2 font-medium text-foreground">{t("suggestionLabel")}</h4>
                  <p className="text-sm leading-relaxed text-muted-foreground">
                    {mistake.suggestion}
                  </p>
                </div>
              </div>
            </AccordionContent>
          </AccordionItem>
        )
      })}
    </Accordion>
  )
}

export interface MistakesByRuleTypeProps {
  mistakes: ThesisMistake[]
  sortBy: "type" | "count" | "location"
  expandedValues?: string[]
  onExpandedChange?: (values: string[]) => void
}

export const MistakesByRuleType = ({
  mistakes,
  sortBy,
  expandedValues,
  onExpandedChange,
}: MistakesByRuleTypeProps) => {
  const t = useTranslations("review")
  const groupedMistakes = useMemo(() => {
    const groups = new Map<string, ThesisMistake[]>()
    mistakes.forEach((mistake) => {
      const existing = groups.get(mistake.rule_type)
      if (existing !== undefined) {
        existing.push(mistake)
      } else {
        groups.set(mistake.rule_type, [mistake])
      }
    })

    return Array.from(groups.entries()).sort((a, b) => {
      if (sortBy === "count") return b[1].length - a[1].length
      if (sortBy === "type") return a[0].localeCompare(b[0])
      return 0
    })
  }, [mistakes, sortBy])

  if (groupedMistakes.length === 0) {
    return (
      <Card>
        <CardContent className="flex min-h-[200px] items-center justify-center p-6">
          <div className="text-center text-muted-foreground">
            <Search className="mx-auto mb-3 h-12 w-12" />
            <p>{t("noMatchingMistakes")}</p>
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
    <Accordion
      className="space-y-4"
      type="multiple"
      value={expandedValues}
      onValueChange={onExpandedChange}
    >
      {groupedMistakes.map(([ruleType, items]) => (
        <AccordionItem key={ruleType} className="rounded-lg border-2" value={ruleType}>
          <AccordionTrigger className="px-4 hover:no-underline">
            <div className="flex items-center gap-3">
              <AlertCircle className="h-5 w-5 text-destructive" />
              <span className="text-base font-semibold">{ruleType}</span>
              <Badge variant="secondary">{items.length}</Badge>
            </div>
          </AccordionTrigger>
          <AccordionContent className="px-4 pb-4">
            <MistakeList mistakes={items} />
          </AccordionContent>
        </AccordionItem>
      ))}
    </Accordion>
  )
}
