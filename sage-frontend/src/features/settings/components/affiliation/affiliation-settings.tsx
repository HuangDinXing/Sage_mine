"use client"

import { useAffiliation } from "@/features/settings/hooks/use-affiliation"

import { SettingsPageShell } from "../shared/settings-page-shell"

import { AffiliationForm } from "./affiliation-form"

export const AffiliationSettings = () => {
  const { affiliation, isLoading, upsertAffiliation, isUpserting } = useAffiliation()

  return (
    <SettingsPageShell isLoading={false}>
      <AffiliationForm
        affiliation={affiliation}
        isLoading={isLoading}
        isUpserting={isUpserting}
        upsertAffiliation={upsertAffiliation}
      />
    </SettingsPageShell>
  )
}
