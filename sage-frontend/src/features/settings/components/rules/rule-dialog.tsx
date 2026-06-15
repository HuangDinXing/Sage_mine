"use client"

import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import type { Rule } from "@/features/settings/types/user-config"

interface RuleDialogProps {
  open: boolean
  isEditing: boolean
  form: Rule
  onOpenChange: (open: boolean) => void
  onFormChange: (form: Rule) => void
  onSave: () => void
  onCancel: () => void
}

// Presentational add/edit dialog. Form state is owned by CustomRulesEditor so
// there is no effect-driven reset here.
export const RuleDialog = ({
  open,
  isEditing,
  form,
  onOpenChange,
  onFormChange,
  onSave,
  onCancel,
}: RuleDialogProps) => {
  const t = useTranslations("settings.rules")
  const tCommon = useTranslations("common")
  const canSave = form.name.trim() !== ""

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-md">
        <DialogHeader>
          <DialogTitle>{isEditing ? t("editRuleTitle") : t("addRuleTitle")}</DialogTitle>
          <DialogDescription>{t("ruleDialogDescription")}</DialogDescription>
        </DialogHeader>

        <FieldGroup className="gap-4 pt-2">
          <Field>
            <FieldLabel htmlFor="rule-name">{t("nameLabel")}</FieldLabel>
            <Input
              id="rule-name"
              value={form.name}
              onChange={(e) => onFormChange({ ...form, name: e.target.value })}
            />
          </Field>

          <Field>
            <FieldLabel htmlFor="rule-description">{t("descriptionLabel")}</FieldLabel>
            <Textarea
              id="rule-description"
              value={form.description}
              onChange={(e) => onFormChange({ ...form, description: e.target.value })}
            />
          </Field>

          <Field>
            <FieldLabel htmlFor="rule-additional">{t("additionalLabel")}</FieldLabel>
            <Textarea
              id="rule-additional"
              value={form.additional ?? ""}
              onChange={(e) => onFormChange({ ...form, additional: e.target.value })}
            />
          </Field>
        </FieldGroup>

        <DialogFooter>
          <div className="flex w-full flex-wrap justify-end gap-2 pt-4">
            <Button variant="outline" onClick={onCancel}>
              {tCommon("cancel")}
            </Button>
            <Button disabled={!canSave} onClick={onSave}>
              {isEditing ? tCommon("save") : t("addButton")}
            </Button>
          </div>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
