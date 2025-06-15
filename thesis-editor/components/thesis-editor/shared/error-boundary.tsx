"use client"

import type { ReactNode } from "react";
import { Component } from "react"

interface ErrorBoundaryProps {
  children: ReactNode
  fallback?: ReactNode
  onError?: (error: Error, errorInfo: any) => void
}

interface ErrorBoundaryState {
  hasError: boolean
  error?: Error
}

export class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props)
    this.state = { hasError: false }
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, error }
  }

  componentDidCatch(error: Error, errorInfo: any) {
    this.props.onError?.(error, errorInfo)
  }

  async render() {
    if (this.state.hasError) {
      if (this.props.fallback) {
        return await this.props.fallback
      }

      return (
        <div className="flex h-32 items-center justify-center rounded border border-red-200 bg-red-50 p-4">
          <div className="text-center">
            <p className="font-medium text-red-800">Something went wrong</p>
            <p className="text-sm text-red-600">{this.state.error?.message}</p>
            <button
              className="mt-2 rounded bg-red-600 px-3 py-1 text-sm text-white hover:bg-red-700"
              onClick={() => this.setState({ hasError: false, error: undefined })}
            >
              Try again
            </button>
          </div>
        </div>
      )
    }

    return await this.props.children
  }
}
