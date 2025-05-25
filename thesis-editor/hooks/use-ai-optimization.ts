import { useState, useEffect } from "react"
import { optimizeMarkdown, type AiOptimizationResult } from "@/services/ai-optimization"
import { useToast } from "@/hooks/use-toast"

/**
 * Configuration options for the AI optimization hook
 */
interface UseAiOptimizationOptions {
  /** The original markdown content to optimize */
  originalContent: string
}

/**
 * Return type for the AI optimization hook
 */
interface AiOptimizationState {
  /** The AI-optimized content, null while loading */
  optimizedContent: string | null
  /** Whether optimization is currently in progress */
  isLoading: boolean
  /** Error message if optimization failed, null otherwise */
  error: string | null
}

/**
 * Hook for managing AI optimization of markdown content.
 *
 * This hook automatically triggers optimization when originalContent changes
 * and provides loading, error, and success states.
 *
 * Features:
 * - Automatic optimization on content change
 * - Loading state management
 * - Error handling with user-friendly messages
 * - Toast notifications for errors
 * - Manual content updates for diff state synchronization
 */
export function useAiOptimization({
  originalContent,
}: UseAiOptimizationOptions): AiOptimizationState {
  const [optimizedContent, setOptimizedContent] = useState<string | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const { toast } = useToast()

  useEffect(() => {
    /**
     * Performs the AI optimization request and handles the response
     */
    async function performOptimization() {
      try {
        setIsLoading(true)
        setError(null)

        const result: AiOptimizationResult = await optimizeMarkdown(originalContent)
        setOptimizedContent(result.optimizedContent)
      } catch (err) {
        console.error("Error optimizing content:", err)

        const errorMessage = getErrorMessage(err)
        setError(`Failed to optimize content. ${errorMessage}`)

        showErrorToast(errorMessage)
      } finally {
        setIsLoading(false)
      }
    }

    performOptimization()
  }, [originalContent, toast])

  /**
   * Shows an error toast notification
   */
  function showErrorToast(errorMessage: string) {
    toast({
      title: "Optimization failed",
      description: errorMessage,
      variant: "destructive",
    })
  }

  return {
    optimizedContent,
    isLoading,
    error,
  }
}

/**
 * Extracts a user-friendly error message from an error object
 */
function getErrorMessage(error: unknown): string {
  if (error instanceof Error) {
    return error.message
  }
  return "An unknown error occurred during optimization."
}
