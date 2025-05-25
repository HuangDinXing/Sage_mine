import { NextResponse } from "next/server"

interface AiOptimizationSimulationResult {
  optimizedContent: string
}

// Hardcoded examples for optimized content
const hardcodedOptimizedContent = `# Optimized Document Title

This is the *optimized* version of the introduction. It's **clearer** and more concise.

## Optimized Section 1

This section has been improved for better flow.

- Optimized Item 1
- Optimized Item 2
- Optimized Item 3

## Optimized Section 2

Further refinements have been made here.

\`\`\`python
# Optimized code block
print("Hello, Optimized World!")
\`\`\`
`

async function simulateAiOptimization(
  markdownContent: string, // Original content, not used for returning hardcoded response
  options?: { delay?: number; stream?: boolean }
): Promise<AiOptimizationSimulationResult> {
  const { delay = 50 } = options || {}

  // Simulate delay for AI processing
  await new Promise(resolve => setTimeout(resolve, delay * 10 + Math.random() * 50))

  return {
    optimizedContent: hardcodedOptimizedContent,
  }
}

export async function POST(req: Request) {
  try {
    const { markdownContent, stream } = await req.json()

    if (typeof markdownContent !== "string") {
      return NextResponse.json({ error: "Invalid markdownContent" }, { status: 400 })
    }

    // Simulate AI optimization
    const { optimizedContent } = await simulateAiOptimization(markdownContent, {
      stream,
    })

    // For non-streaming, just return the full content
    return NextResponse.json({ optimizedContent })
  } catch (error) {
    console.error("Error in AI optimization API:", error)
    const errorMessage = error instanceof Error ? error.message : "An unknown error occurred"
    return NextResponse.json(
      {
        error: "Failed to optimize content due to an internal error.",
        details: errorMessage,
      },
      { status: 500 }
    )
  }
}
