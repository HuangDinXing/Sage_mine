"use client"

import { useState } from "react"

import { useUnsavedChangesGuard } from "@/components/layout/unsaved-changes-guard"
import type { UserConfigUpdate } from "@/features/settings/types/user-config"

interface UseSettingsFormOptions<TValues> {
  initial: TValues
  buildUpdate: (values: TValues) => UserConfigUpdate | null
  save: (update: UserConfigUpdate) => Promise<unknown>
}

// Shared dirty-tracking + unsaved-changes guard + save flow for the simple
// user-config forms (general, rules). Values are seeded once; after a save the
// refetched config matches them, so isDirty settles back to false. The provider
// form has its own state machine (use-provider-form).
export function useSettingsForm<TValues>({
  initial,
  buildUpdate,
  save,
}: UseSettingsFormOptions<TValues>) {
  const [values, setValues] = useState<TValues>(initial)

  const isDirty = JSON.stringify(values) !== JSON.stringify(initial)
  useUnsavedChangesGuard(isDirty)

  const handleSave = async () => {
    const update = buildUpdate(values)
    if (update !== null) {
      await save(update)
    }
  }

  return { values, setValues, isDirty, handleSave }
}
