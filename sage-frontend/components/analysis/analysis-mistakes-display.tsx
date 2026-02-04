import { useMemo } from "react"

import { AlertCircle, Search } from "lucide-react"

import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent } from "@/components/ui/card"
import { Separator } from "@/components/ui/separator"
import type { ThesisMistake } from "@/types/analysis"

import { truncateText } from "./analysis-utils"

const getMistakeKey = (mistake: ThesisMistake, index: number): string => {
  return `${mistake.rule_type}-${mistake.location}-${index}`
}

const MistakeList = ({ mistakes }: { mistakes: ThesisMistake[] }) => {
  return (
    <Accordion type="single" collapsible className="space-y-2">
      {mistakes.map((mistake, index) => {
        const key = getMistakeKey(mistake, index)
        return (
          <AccordionItem key={key} value={key} className="group rounded-lg border bg-card px-4">
            <AccordionTrigger className="hover:no-underline">
              <div className="flex w-full items-center justify-between gap-3 text-left">
                <div className="flex flex-col gap-2">
                  <Badge variant="outline" className="w-fit  truncate font-mono text-xs">
                    {mistake.location}
                  </Badge>
                  <p className="text-sm text-muted-foreground group-data-[state=open]:hidden">
                    {truncateText(mistake.explanation, 100)}
                  </p>
                </div>
              </div>
            </AccordionTrigger>
            <AccordionContent>
              <div className="space-y-4 border-t pt-4">
                <div>
                  <h4 className="mb-2 font-medium text-foreground">Explanation:</h4>
                  <p className="text-sm leading-relaxed text-muted-foreground">
                    {mistake.explanation}
                  </p>
                </div>
                <Separator />
                <div>
                  <h4 className="mb-2 font-medium text-foreground">Suggestion:</h4>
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
  const groupedMistakes = useMemo(() => {
    const groups: Record<string, ThesisMistake[]> = {}
    mistakes.forEach(mistake => {
      if (!groups[mistake.rule_type]) {
        groups[mistake.rule_type] = []
      }
      groups[mistake.rule_type].push(mistake)
    })

    const sortedGroups = Object.entries(groups).sort((a, b) => {
      if (sortBy === "count") return b[1].length - a[1].length
      if (sortBy === "type") return a[0].localeCompare(b[0])
      return 0
    })

    return Object.fromEntries(sortedGroups)
  }, [mistakes, sortBy])

  if (Object.keys(groupedMistakes).length === 0) {
    return (
      <Card>
        <CardContent className="flex min-h-[200px] items-center justify-center p-6">
          <div className="text-center text-muted-foreground">
            <Search className="mx-auto mb-3 h-12 w-12" />
            <p>No matching mistakes</p>
          </div>
        </CardContent>
      </Card>
    )
  }

  return (
    <Accordion
      type="multiple"
      className="space-y-4"
      value={expandedValues}
      onValueChange={onExpandedChange}
    >
      {Object.entries(groupedMistakes).map(([ruleType, items]) => (
        <AccordionItem key={ruleType} value={ruleType} className="rounded-lg border-2">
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
