"use client"

import AffiliationForm from "@/components/settings/affiliation-form"
import { SettingsPageShell } from "@/components/settings/settings-page-shell"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { useAffiliation } from "@/hooks/use-affiliation"

export default function AffiliationSettingsPage() {
  const { affiliation, isLoading, upsertAffiliation, isUpserting } = useAffiliation()

  return (
    <SettingsPageShell isLoading={false}>
      <Card>
        <CardHeader>
          <CardTitle>Affiliation</CardTitle>
          <CardDescription>
            Enter your institution details. This information is used to identify your academic or
            organizational affiliation.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <AffiliationForm
            affiliation={affiliation}
            isLoading={isLoading}
            isUpserting={isUpserting}
            upsertAffiliation={upsertAffiliation}
          />
        </CardContent>
      </Card>
    </SettingsPageShell>
  )
}
