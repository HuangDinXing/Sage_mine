import { Loader2 } from "lucide-react"

export function OptimizationLoading() {
  return (
    <div className="flex h-full flex-col items-center justify-center p-6">
      <Loader2 className="mb-4 h-8 w-8 animate-spin text-primary" />
      <h3 className="mb-2 text-lg font-medium">Optimizing your content</h3>
      <p className="max-w-md text-center text-sm text-muted-foreground">
        Our AI is analyzing your markdown and suggesting improvements to enhance clarity, structure,
        and readability.
      </p>
    </div>
  )
}
