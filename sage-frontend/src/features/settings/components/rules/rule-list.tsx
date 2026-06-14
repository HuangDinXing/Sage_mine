"use client"

import { Edit, ListChecks, Plus, Search, Trash2 } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty"
import {
  Item,
  ItemActions,
  ItemContent,
  ItemDescription,
  ItemGroup,
  ItemTitle,
} from "@/components/ui/item"
import type { Rule } from "@/features/settings/types/user-config"

interface RuleListProps {
  rules: Rule[]
  query: string
  onAdd: () => void
  onEdit: (index: number) => void
  onDelete: (index: number) => void
}

// Renders the rules collection: empty state, no-match state, or the item list.
// Filtering happens here so the editor only owns the source list and dialog.
export const RuleList = ({ rules, query, onAdd, onEdit, onDelete }: RuleListProps) => {
  const t = useTranslations("settings.rules")

  const normalizedQuery = query.trim().toLowerCase()
  const visibleRules = rules
    .map((rule, index) => ({ rule, index }))
    .filter(
      ({ rule }) =>
        normalizedQuery === "" ||
        `${rule.name} ${rule.description}`.toLowerCase().includes(normalizedQuery)
    )

  if (rules.length === 0) {
    return (
      <Empty className="border border-dashed">
        <EmptyHeader>
          <EmptyMedia variant="icon">
            <ListChecks />
          </EmptyMedia>
          <EmptyTitle>{t("emptyTitle")}</EmptyTitle>
          <EmptyDescription>{t("emptyDescription")}</EmptyDescription>
        </EmptyHeader>
        <EmptyContent>
          <Button size="sm" onClick={onAdd}>
            <Plus /> {t("addRuleButton")}
          </Button>
        </EmptyContent>
      </Empty>
    )
  }

  if (visibleRules.length === 0) {
    return (
      <Empty className="border border-dashed">
        <EmptyHeader>
          <EmptyMedia variant="icon">
            <Search />
          </EmptyMedia>
          <EmptyTitle>{t("noMatchTitle")}</EmptyTitle>
          <EmptyDescription>{t("noMatchDescription")}</EmptyDescription>
        </EmptyHeader>
      </Empty>
    )
  }

  return (
    <ItemGroup className="gap-2">
      {visibleRules.map(({ rule, index }) => (
        <Item key={`${rule.name !== "" ? rule.name : "unnamed"}-${index}`} variant="outline">
          <ItemContent>
            <ItemTitle>
              {rule.name !== "" ? (
                rule.name
              ) : (
                <span className="text-muted-foreground">{t("unnamed")}</span>
              )}
            </ItemTitle>
            {rule.description !== "" ? <ItemDescription>{rule.description}</ItemDescription> : null}
          </ItemContent>
          <ItemActions>
            <Button
              aria-label={t("editRuleAria")}
              className="h-8 w-8"
              size="icon"
              variant="ghost"
              onClick={() => {
                onEdit(index)
              }}
            >
              <Edit />
            </Button>
            <Button
              aria-label={t("deleteRuleAria")}
              className="h-8 w-8 text-destructive hover:text-destructive"
              size="icon"
              variant="ghost"
              onClick={() => {
                onDelete(index)
              }}
            >
              <Trash2 />
            </Button>
          </ItemActions>
        </Item>
      ))}
    </ItemGroup>
  )
}
