"use client"

import { useEffect, useState } from "react"

import { Plus, RefreshCcw, Search } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import { InputGroup, InputGroupAddon, InputGroupInput } from "@/components/ui/input-group"
import type { Rule } from "@/features/settings/types/user-config"

import { RuleDialog } from "./rule-dialog"
import { RuleList } from "./rule-list"

const EMPTY_RULE: Rule = { name: "", description: "", additional: "" }

interface CustomRulesEditorProps {
  rules?: Rule[]
  defaultRules?: Rule[]
  isLoadingDefaults?: boolean
  onChange?: (rules: Rule[]) => void
}

export const CustomRulesEditor = ({
  rules = [],
  defaultRules,
  isLoadingDefaults = false,
  onChange,
}: CustomRulesEditorProps) => {
  const t = useTranslations("settings.rules")
  const [items, setItems] = useState<Rule[]>(rules)
  const [query, setQuery] = useState("")
  const [isDialogOpen, setIsDialogOpen] = useState(false)
  const [editingIndex, setEditingIndex] = useState<number | null>(null)
  const [form, setForm] = useState<Rule>(EMPTY_RULE)

  useEffect(() => {
    setItems(rules)
  }, [rules])

  const commit = (next: Rule[]) => {
    setItems(next)
    onChange?.(next)
  }

  const openNewRuleDialog = () => {
    setEditingIndex(null)
    setForm(EMPTY_RULE)
    setIsDialogOpen(true)
  }

  const openEditRuleDialog = (index: number) => {
    const selected = items.at(index)
    if (selected === undefined) return
    setEditingIndex(index)
    setForm({
      name: selected.name,
      description: selected.description,
      additional: selected.additional ?? "",
    })
    setIsDialogOpen(true)
  }

  const deleteRule = (index: number) => {
    if (!confirm(t("deleteConfirm"))) return
    commit(items.filter((_, i) => i !== index))
  }

  const saveFromDialog = () => {
    if (form.name.trim() === "") return
    const next =
      editingIndex === null
        ? [...items, { ...form }]
        : items.map((rule, i) => (i === editingIndex ? { ...form } : rule))
    commit(next)
    setIsDialogOpen(false)
  }

  const resetToDefaults = () => {
    if (defaultRules === undefined) return
    if (!confirm(t("resetConfirm"))) return
    commit(defaultRules)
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
            disabled={defaultRules === undefined || isLoadingDefaults}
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

      <RuleList
        query={query}
        rules={items}
        onAdd={openNewRuleDialog}
        onDelete={deleteRule}
        onEdit={openEditRuleDialog}
      />

      <RuleDialog
        form={form}
        isEditing={editingIndex !== null}
        open={isDialogOpen}
        onFormChange={setForm}
        onOpenChange={setIsDialogOpen}
        onSave={saveFromDialog}
        onCancel={() => {
          setIsDialogOpen(false)
        }}
      />
    </div>
  )
}
