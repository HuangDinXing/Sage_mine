"use client"

import { Building2 } from "lucide-react"

import { SettingsPageShell } from "@/components/settings/settings-page-shell"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import AffiliationForm from "@/components/user-config/affiliation-form"
import { useAffiliation } from "@/hooks/use-affiliation"

export default function AffiliationSettingsPage() {
  const { affiliation, isLoading, upsertAffiliation, isUpserting } = useAffiliation()

  return (
    <SettingsPageShell
      description="Manage your institution details"
      icon={Building2}
      isLoading={false}
      title="Affiliation"
    >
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
