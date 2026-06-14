"use client"

import { Card, CardContent, CardFooter, CardHeader } from "@/components/ui/card"

export const ThesisListSkeleton = ({ count = 6 }: { count?: number }) => (
  <div className="@container">
    <div className="grid gap-4 @2xl:grid-cols-2 @2xl:gap-6 @5xl:grid-cols-3">
      {Array.from({ length: count }, (_, i) => (
        <Card key={`skeleton-item-${i}`} className="animate-pulse">
          <CardHeader className="p-4 pb-2">
            <div className="flex items-start gap-3">
              <div className="h-9 w-9 rounded-md bg-muted" />
              <div className="min-w-0 flex-1 space-y-2">
                <div className="h-4 w-3/4 rounded bg-muted" />
                <div className="h-3 w-1/2 rounded bg-muted" />
              </div>
            </div>
          </CardHeader>
          <CardContent className="space-y-2 p-4 pt-1">
            <div className="h-3 w-2/3 rounded bg-muted" />
            <div className="flex gap-1.5">
              <div className="h-5 w-16 rounded-full bg-muted" />
              <div className="h-5 w-12 rounded-full bg-muted" />
            </div>
          </CardContent>
          <CardFooter className="flex items-center justify-between border-t px-4 py-2.5">
            <div className="h-3 w-24 rounded bg-muted" />
            <div className="h-6 w-24 rounded-full bg-muted" />
          </CardFooter>
        </Card>
      ))}
    </div>
  </div>
)

export default ThesisListSkeleton
