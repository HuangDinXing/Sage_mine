"use client"

import { useEffect, useState } from "react"

import { Edit, ListChecks, Plus, RefreshCcw, Search, Trash2 } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty"
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { InputGroup, InputGroupAddon, InputGroupInput } from "@/components/ui/input-group"
import {
  Item,
  ItemActions,
  ItemContent,
  ItemDescription,
  ItemGroup,
  ItemTitle,
} from "@/components/ui/item"
import { Textarea } from "@/components/ui/textarea"
import type { Rule } from "@/features/settings/types/user-config"

interface Props {
  rules?: Rule[]
  defaultRules?: Rule[]
  isLoadingDefaults?: boolean
  onChange?: (rules: Rule[]) => void
}

export default function CustomRulesEditor({
  rules = [],
  defaultRules,
  isLoadingDefaults = false,
  onChange,
}: Props) {
  const t = useTranslations("settings.rules")
  const tCommon = useTranslations("common")
  const [items, setItems] = useState<Rule[]>(rules)
  const [query, setQuery] = useState("")
  const [isDialogOpen, setIsDialogOpen] = useState(false)
  const [editingIndex, setEditingIndex] = useState<number | null>(null)
  const [form, setForm] = useState<Rule>({ name: "", description: "", additional: "" })

  useEffect(() => {
    setItems(rules)
  }, [rules])

  const openNewRuleDialog = () => {
    setEditingIndex(null)
    setForm({ name: "", description: "", additional: "" })
    setIsDialogOpen(true)
  }

  const openEditRuleDialog = (index: number) => {
    // Guard against invalid indices to avoid unsafe dynamic object access
    if (index < 0 || index >= items.length) return

    setEditingIndex(index)
    const selected = items.at(index) ?? { name: "", description: "", additional: "" }
    setForm({
      name: selected.name,
      description: selected.description,
      additional: selected.additional ?? "",
    })
    setIsDialogOpen(true)
  }

  const deleteRule = (index: number) => {
    const ok = confirm(t("deleteConfirm"))
    if (!ok) return
    const newItems = items.filter((_, i) => i !== index)
    setItems(newItems)
    if (typeof onChange === "function") onChange(newItems)
  }

  const saveFromDialog = () => {
    if (!form.name.trim()) return
    let newItems: Rule[]

    if (editingIndex === null) {
      newItems = [...items, { ...form }]
    } else {
      newItems = items.map((r, i) => (i === editingIndex ? { ...form } : r))
    }

    setItems(newItems)
    if (typeof onChange === "function") onChange(newItems)
    setIsDialogOpen(false)
  }

  const cancelDialog = () => {
    setIsDialogOpen(false)
  }

  const resetToDefaults = () => {
    if (!defaultRules) {
      return
    }

    const ok = confirm(t("resetConfirm"))
    if (!ok) return

    setItems(defaultRules)
    if (typeof onChange === "function") onChange(defaultRules)
  }

  const normalizedQuery = query.trim().toLowerCase()
  const visibleRules = items
    .map((rule, index) => ({ rule, index }))
    .filter(
      ({ rule }) =>
        normalizedQuery === "" ||
        `${rule.name} ${rule.description}`.toLowerCase().includes(normalizedQuery)
    )

  let listContent: React.ReactNode
  if (items.length === 0) {
    listContent = (
      <Empty className="border border-dashed">
        <EmptyHeader>
          <EmptyMedia variant="icon">
            <ListChecks />
          </EmptyMedia>
          <EmptyTitle>{t("emptyTitle")}</EmptyTitle>
          <EmptyDescription>{t("emptyDescription")}</EmptyDescription>
        </EmptyHeader>
        <EmptyContent>
          <Button size="sm" onClick={openNewRuleDialog}>
            <Plus /> {t("addRuleButton")}
          </Button>
        </EmptyContent>
      </Empty>
    )
  } else if (visibleRules.length === 0) {
    listContent = (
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
  } else {
    listContent = (
      <ItemGroup className="gap-2">
        {visibleRules.map(({ rule, index }) => (
          <Item key={`${rule.name || "unnamed"}-${index}`} variant="outline">
            <ItemContent>
              <ItemTitle>
                {rule.name || <span className="text-muted-foreground">{t("unnamed")}</span>}
              </ItemTitle>
              {rule.description ? <ItemDescription>{rule.description}</ItemDescription> : null}
            </ItemContent>
            <ItemActions>
              <Button
                aria-label={t("editRuleAria")}
                className="h-8 w-8"
                size="icon"
                variant="ghost"
                onClick={() => {
                  openEditRuleDialog(index)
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
                  deleteRule(index)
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

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
        <InputGroup className="h-9 sm:max-w-xs">
          <InputGroupInput
            placeholder={t("searchPlaceholder")}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <InputGroupAddon>
            <Search />
          </InputGroupAddon>
        </InputGroup>
        <div className="flex items-center gap-2 self-end sm:self-auto">
          <Button
            disabled={!defaultRules || isLoadingDefaults}
            size="sm"
            variant="outline"
            onClick={resetToDefaults}
          >
            <RefreshCcw /> {t("resetButton")}
          </Button>
          <Button size="sm" onClick={openNewRuleDialog}>
            <Plus /> {t("addRuleButton")}
          </Button>
        </div>
      </div>

      {listContent}

      {/* Dialog for add/edit */}
      <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>
              {editingIndex === null ? t("addRuleTitle") : t("editRuleTitle")}
            </DialogTitle>
          </DialogHeader>

          <FieldGroup className="gap-4 pt-2">
            <Field>
              <FieldLabel htmlFor="rule-name">{t("nameLabel")}</FieldLabel>
              <Input
                id="rule-name"
                value={form.name}
                onChange={(e) => setForm((prev) => ({ ...prev, name: e.target.value }))}
              />
            </Field>

            <Field>
              <FieldLabel htmlFor="rule-description">{t("descriptionLabel")}</FieldLabel>
              <Textarea
                id="rule-description"
                value={form.description}
                onChange={(e) => setForm((prev) => ({ ...prev, description: e.target.value }))}
              />
            </Field>

            <Field>
              <FieldLabel htmlFor="rule-additional">{t("additionalLabel")}</FieldLabel>
              <Textarea
                id="rule-additional"
                value={form.additional ?? ""}
                onChange={(e) => setForm((prev) => ({ ...prev, additional: e.target.value }))}
              />
            </Field>
          </FieldGroup>

          <DialogFooter>
            <div className="flex w-full flex-wrap justify-end gap-2 pt-4">
              <Button variant="outline" onClick={cancelDialog}>
                {tCommon("cancel")}
              </Button>
              <Button disabled={!form.name.trim()} onClick={saveFromDialog}>
                {editingIndex === null ? t("addButton") : tCommon("save")}
              </Button>
            </div>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}
