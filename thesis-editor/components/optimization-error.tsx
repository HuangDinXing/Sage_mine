import { Button } from "@/components/ui/button"

interface OptimizationErrorProps {
  error: string
  onRetry?: () => void
  onCancel: () => void
}

export function OptimizationError({ error, onRetry, onCancel }: OptimizationErrorProps) {
  return (
    <div className="flex h-full flex-col items-center justify-center p-6">
      <div className="mb-4 text-destructive">
        <svg
          className="h-8 w-8"
          fill="none"
          height="24"
          stroke="currentColor"
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth="2"
          viewBox="0 0 24 24"
          width="24"
          xmlns="http://www.w3.org/2000/svg"
        >
          <circle cx="12" cy="12" r="10" />
          <line x1="12" x2="12" y1="8" y2="12" />
          <line x1="12" x2="12.01" y1="16" y2="16" />
        </svg>
      </div>
      <h3 className="mb-2 text-lg font-medium">Optimization Failed</h3>
      <p className="mb-4 max-w-md text-center text-sm text-muted-foreground">{error}</p>
      <div className="flex gap-2">
        {onRetry ? (
          <Button variant="outline" onClick={onRetry}>
            Retry
          </Button>
        ) : null}
        <Button onClick={onCancel}>Close</Button>
      </div>
    </div>
  )
}
