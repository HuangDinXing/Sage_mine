"use client"

import { Card, CardContent, CardHeader } from "@/components/ui/card"

export const ThesisListSkeleton = ({ count = 6 }: { count?: number }) => (
  <div className="grid gap-8 sm:grid-cols-1 md:grid-cols-2 lg:grid-cols-3">
    {Array.from({ length: count }, (_, i) => (
      <Card key={`skeleton-item-${i}`} className="min-h-[220px] animate-pulse">
        <CardHeader className="flex items-center gap-3">
          <div className="h-8 w-8 rounded-full bg-muted" />
          <div className="flex-1">
            <div className="mb-2 h-4 w-3/4 rounded bg-muted" />
            <div className="h-3 w-1/2 rounded bg-muted" />
          </div>
        </CardHeader>
        <CardContent>
          <div className="space-y-2">
            <div className="h-3 rounded bg-muted" />
            <div className="h-3 w-5/6 rounded bg-muted" />
            <div className="h-3 w-4/6 rounded bg-muted" />
          </div>
        </CardContent>
      </Card>
    ))}
  </div>
)

export default ThesisListSkeleton
