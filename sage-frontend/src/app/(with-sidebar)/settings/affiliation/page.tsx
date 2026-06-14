"use client"

import { AffiliationForm, SettingsPageShell, useAffiliation } from "@/features/settings"

export default function AffiliationSettingsPage() {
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
