"use client"

import AffiliationForm from "@/components/settings/affiliation-form"
import { SettingsPageShell } from "@/components/settings/settings-page-shell"
import { useAffiliation } from "@/hooks/use-affiliation"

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
