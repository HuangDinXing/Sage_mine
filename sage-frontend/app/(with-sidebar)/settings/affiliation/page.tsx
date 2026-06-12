"use client"

import { Building2 } from "lucide-react"

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import AffiliationForm from "@/components/user-config/affiliation-form"
import { useAffiliation } from "@/hooks/use-affiliation"

export default function AffiliationSettingsPage() {
  const { affiliation, isLoading, upsertAffiliation, isUpserting } = useAffiliation()

  return (
    <div className="container mx-auto max-w-2xl p-6">
      <div className="mb-6">
        <div className="flex items-center gap-2 text-lg font-semibold">
          <Building2 className="h-5 w-5" />
          <span>Affiliation</span>
        </div>
        <p className="text-sm text-muted-foreground">Manage your institution details</p>
      </div>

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
    </div>
  )
}
