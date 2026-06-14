"use client"

import type { ReactNode } from "react"

interface EmptyStateProps {
  title: string
  description?: string
  icon?: ReactNode
  action?: ReactNode
  className?: string
}

export const EmptyState = ({
  title,
  description,
  icon,
  action,
  className = "",
}: EmptyStateProps) => (
  <div className={`flex h-full items-center justify-center p-8 ${className}`}>
    <div className="text-center">
      {icon != null ? (
        <div className="mb-4 flex justify-center text-muted-foreground">{icon}</div>
      ) : null}
      <h3 className="mb-2 text-lg font-medium text-foreground">{title}</h3>
      {description != null && description !== "" ? (
        <p className="mb-4 text-sm text-muted-foreground">{description}</p>
      ) : null}
      {action ?? null}
    </div>
  </div>
)
