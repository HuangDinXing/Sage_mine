"use client"

import { useTranslations } from "next-intl"

import {
  Field,
  FieldContent,
  FieldDescription,
  FieldLabel,
  FieldLegend,
  FieldSet,
  FieldTitle,
} from "@/components/ui/field"
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group"
import {
  ReviewerMode,
  REVIEWER_MODE_LABELS,
  REVIEWER_MODE_OPTIONS,
  isReviewerMode,
} from "@/features/settings/types/user-config"

// Maps avoid dynamic record indexing (object-injection) when rendering options.
const REVIEWER_MODE_DESCRIPTION_KEYS = new Map<ReviewerMode, string>([
  [ReviewerMode.STABLE, "reviewerModeStableDescription"],
  [ReviewerMode.EXP, "reviewerModeExpDescription"],
])

const REVIEWER_MODE_LABEL_MAP = new Map<string, string>(Object.entries(REVIEWER_MODE_LABELS))

// Choice cards (selectable bordered fields) following the shadcn field docs.
export const ReviewerModeField = ({
  reviewerMode,
  setReviewerMode,
}: {
  reviewerMode: ReviewerMode
  setReviewerMode: (m: ReviewerMode) => void
}) => {
  const t = useTranslations("settings.general")

  return (
    <FieldSet>
      <FieldLegend variant="label">{t("reviewerModeLegend")}</FieldLegend>
      <FieldDescription>{t("reviewerModeDescription")}</FieldDescription>
      <RadioGroup
        value={reviewerMode}
        onValueChange={(v) => {
          if (isReviewerMode(v)) {
            setReviewerMode(v)
          }
        }}
      >
        {REVIEWER_MODE_OPTIONS.map((mode) => (
          <FieldLabel key={mode} htmlFor={`reviewer-mode-${mode}`}>
            <Field orientation="horizontal">
              <FieldContent>
                <FieldTitle>{REVIEWER_MODE_LABEL_MAP.get(mode) ?? mode}</FieldTitle>
                <FieldDescription>
                  {t(REVIEWER_MODE_DESCRIPTION_KEYS.get(mode) ?? "")}
                </FieldDescription>
              </FieldContent>
              <RadioGroupItem id={`reviewer-mode-${mode}`} value={mode} />
            </Field>
          </FieldLabel>
        ))}
      </RadioGroup>
    </FieldSet>
  )
}
