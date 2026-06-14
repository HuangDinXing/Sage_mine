"use client"

import type { ErrorInfo, ReactNode } from "react"
import { Component } from "react"

import { useTranslations } from "next-intl"

interface ErrorBoundaryProps {
  children: ReactNode
  fallback?: ReactNode
  onError?: (error: Error, errorInfo: ErrorInfo) => void
}

interface ErrorBoundaryState {
  hasError: boolean
  error?: Error
}

// Functional fallback so we can use the useTranslations hook (not available in class components)
function DefaultErrorFallback({ error, onRetry }: { error?: Error; onRetry: () => void }) {
  const t = useTranslations("thesisEditor.shared")

  return (
    <div className="flex h-32 items-center justify-center rounded border border-red-200 bg-red-50 p-4">
      <div className="text-center">
        <p className="font-medium text-red-800">{t("somethingWentWrong")}</p>
        <p className="text-sm text-red-600">{error?.message}</p>
        <button
          className="mt-2 rounded bg-red-600 px-3 py-1 text-sm text-white hover:bg-red-700"
          onClick={onRetry}
        >
          {t("tryAgain")}
        </button>
      </div>
    </div>
  )
}

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props)
    this.state = { hasError: false }
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, error }
  }

  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    this.props.onError?.(error, errorInfo)
  }

  // Explicit ReactNode return: React 19's ReactNode includes thenables, which
  // would otherwise trip promise-function-async on this sync render.
  render(): ReactNode {
    if (this.state.hasError) {
      if (this.props.fallback != null) {
        return this.props.fallback
      }

      return (
        <DefaultErrorFallback
          error={this.state.error}
          onRetry={() => this.setState({ hasError: false, error: undefined })}
        />
      )
    }

    return this.props.children
  }
}
