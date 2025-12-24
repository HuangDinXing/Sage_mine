"use client"

import { useEffect, useState } from "react"

import { Edit, Plus, RefreshCcw, Save, Trash2 } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import {
  Command,
  CommandEmpty,
  CommandInput,
  CommandItem,
  CommandList,
} from "@/components/ui/command"
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import type { Rule } from "@/types/user-config"

interface Props {
  rules?: Rule[]
  defaultRules?: Rule[]
  onSave: (rules: Rule[]) => Promise<void>
  isSaving?: boolean
  isLoadingDefaults?: boolean
  onChange?: (rules: Rule[]) => void
}

export default function CustomRulesEditor({
  rules = [],
  defaultRules,
  onSave,
  isSaving = false,
  isLoadingDefaults = false,
  onChange,
}: Props) {
  const [items, setItems] = useState<Rule[]>(rules)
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
    const ok = confirm("Delete this rule? This cannot be undone.")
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

    const ok = confirm("Reset custom rules to defaults? This cannot be undone.")
    if (!ok) return

    setItems(defaultRules)
    if (typeof onChange === "function") onChange(defaultRules)
  }

  const handleSave = async () => {
    await onSave(items)
  }

  return (
    <Card className="h-full">
      <CardHeader>
        <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <CardTitle>Custom Rules</CardTitle>
            <CardDescription>
              Manage your custom rules (add, edit, remove or reset to defaults)
            </CardDescription>
          </div>
          <div className="flex flex-wrap items-center gap-2 self-end sm:self-auto">
            <Button
              className="w-auto flex-shrink-0"
              size="sm"
              variant="ghost"
              onClick={openNewRuleDialog}
            >
              <Plus className="mr-2 h-4 w-4" /> Add Rule
            </Button>
            <Button
              className="w-auto flex-shrink-0"
              disabled={!defaultRules || isLoadingDefaults}
              size="sm"
              variant="outline"
              onClick={resetToDefaults}
            >
              <RefreshCcw className="mr-2 h-4 w-4" /> Reset
            </Button>
            <Button className="w-auto flex-shrink-0" disabled={isSaving} onClick={handleSave}>
              {isSaving ? (
                <>
                  <span className="mr-2 h-4 w-4 animate-spin rounded-full border-2 border-current border-t-transparent" />
                  Saving...
                </>
              ) : (
                <>
                  <Save className="mr-2 h-4 w-4" /> Save
                </>
              )}
            </Button>
          </div>
        </div>
      </CardHeader>

      <CardContent className="space-y-4 p-4">
        <div className="space-y-2">
          <Command>
            <CommandInput placeholder="Search rules..." />

            <CommandList>
              {items.length === 0 ? (
                <CommandEmpty>No custom rules. Add a new rule or reset to defaults.</CommandEmpty>
              ) : (
                items.map((r, i) => (
                  <CommandItem
                    key={`${r.name || "unnamed"}-${r.description || ""}`}
                    className="mt-2"
                  >
                    <div className="flex w-full items-center justify-between">
                      <div className="min-w-0 truncate pr-4">
                        <div className="font-medium">
                          {r.name || <span className="text-muted-foreground">(unnamed)</span>}
                        </div>
                        {r.description ? (
                          <div className="text-sm text-muted-foreground">{r.description}</div>
                        ) : null}
                      </div>

                      <div className="flex flex-shrink-0 items-center gap-2">
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={e => {
                            e.stopPropagation()
                            openEditRuleDialog(i)
                          }}
                        >
                          <Edit className="h-4 w-4" />
                        </Button>
                        <Button
                          size="sm"
                          variant="destructive"
                          onClick={e => {
                            e.stopPropagation()
                            deleteRule(i)
                          }}
                        >
                          <Trash2 className="h-4 w-4" />
                        </Button>
                      </div>
                    </div>
                  </CommandItem>
                ))
              )}
            </CommandList>
          </Command>
        </div>
      </CardContent>

      {/* Dialog for add/edit */}
      <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>{editingIndex === null ? "Add Rule" : "Edit Rule"}</DialogTitle>
          </DialogHeader>

          <div className="space-y-3 pt-2">
            <div>
              <Label className="mb-1">Name</Label>
              <Input
                value={form.name}
                onChange={e => setForm(prev => ({ ...prev, name: e.target.value }))}
              />
            </div>

            <div>
              <Label className="mb-1">Description</Label>
              <Textarea
                value={form.description}
                onChange={e => setForm(prev => ({ ...prev, description: e.target.value }))}
              />
            </div>

            <div>
              <Label className="mb-1">Additional</Label>
              <Textarea
                value={form.additional ?? ""}
                onChange={e => setForm(prev => ({ ...prev, additional: e.target.value }))}
              />
            </div>
          </div>

          <DialogFooter>
            <div className="flex w-full flex-wrap justify-end gap-2 pt-4">
              <Button className="w-auto flex-shrink-0" variant="outline" onClick={cancelDialog}>
                Cancel
              </Button>
              <Button
                className="w-auto flex-shrink-0"
                disabled={!form.name.trim()}
                onClick={saveFromDialog}
              >
                {editingIndex === null ? "Add" : "Save"}
              </Button>
            </div>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </Card>
  )
}
