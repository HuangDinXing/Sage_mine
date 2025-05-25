import { Sparkles } from "lucide-react"

import { Button } from "@/components/ui/button"

interface NoChangesProps {
  onCancel: () => void
}

export function NoChanges({ onCancel }: NoChangesProps) {
  return (
    <div className="flex h-full flex-col items-center justify-center p-6">
      <div className="mb-4 text-muted-foreground">
        <Sparkles className="h-8 w-8" />
      </div>
      <h3 className="mb-2 text-lg font-medium">No Improvements Needed</h3>
      <p className="mb-4 max-w-md text-center text-sm text-muted-foreground">
        Our AI analyzed your content and found it to be well-written, or no actionable improvements
        were suggested.
      </p>
      <Button onClick={onCancel}>Close</Button>
    </div>
  )
}
