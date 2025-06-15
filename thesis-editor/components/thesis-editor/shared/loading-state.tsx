"use client"

import { LoadingSpinner } from "@/components/thesis-editor/shared/loading-spinner"

interface LoadingStateProps {
  message?: string
  className?: string
}

export const LoadingState = ({ message = "Loading...", className = "" }: LoadingStateProps) => (
    <div
      className={`flex h-full flex-col items-center justify-center space-y-4 text-muted-foreground ${className}`}
    >
      <LoadingSpinner size="lg" />
      <p className="text-sm">{message}</p>
    </div>
  );
