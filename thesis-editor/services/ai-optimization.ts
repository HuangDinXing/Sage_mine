export interface AiOptimizationResult {
  optimizedContent: string
}

export async function optimizeMarkdown(markdownContent: string): Promise<AiOptimizationResult> {
  const response = await fetch("/api/ai/optimize", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ markdownContent }),
  })

  if (!response.ok) {
    const errorData = await response
      .json()
      .catch(() => ({ error: "Failed to parse error response" }))
    throw new Error(
      `Failed to optimize markdown: ${response.status} ${
        response.statusText
      } - ${errorData.error || "Unknown API error"}`
    )
  }

  const result: AiOptimizationResult = await response.json()
  return result
}
