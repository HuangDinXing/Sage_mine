import { NextResponse } from "next/server"

import type { Thesis } from "@/models/thesis"

export async function POST(request: Request) {
  try {
    const { query, thesis } = (await request.json()) as { query: string; thesis: Thesis }

    // Simulate processing delay
    await new Promise(resolve => setTimeout(resolve, 1000))

    const response = generateAiResponse(query, thesis)

    return NextResponse.json({ response })
  } catch (error) {
    console.error("Error generating AI response:", error)
    return NextResponse.json({ error: "Failed to generate AI response" }, { status: 500 })
  }
}

function generateAiResponse(query: string, thesis: Thesis): string {
  // This is a simple mock of AI responses
  // In a real app, you would call an AI API here

  if (query.toLowerCase().includes("review") && query.toLowerCase().includes("method")) {
    return "I've reviewed your method section. The approach is sound, but you might want to provide more details about the experimental setup and the rationale behind your chosen parameters. Consider adding a diagram to illustrate the workflow."
  }

  if (query.toLowerCase().includes("review") && query.toLowerCase().includes("experimental")) {
    return "Your experimental design looks good overall. I would suggest adding a control group to strengthen your findings. Also, consider discussing potential confounding variables and how you've addressed them."
  }

  if (query.toLowerCase().includes("improve")) {
    return "To improve your document, consider adding more visual elements like charts or diagrams. Your arguments would be stronger with additional quantitative data. Also, the conclusion could be more impactful if you explicitly state the implications of your findings."
  }

  if (query.toLowerCase().includes("structure") || query.toLowerCase().includes("organization")) {
    return "The structure of your document is logical, but you might want to add subheadings to break up longer sections. Consider moving the methodology section before the literature review for a more natural flow. A table of contents would also help readers navigate your document."
  }

  if (query.toLowerCase().includes("clarity") || query.toLowerCase().includes("writing")) {
    return "To improve clarity, try shortening some of your longer sentences. Replace jargon with simpler terms where possible, and define technical terms when they're first introduced. Adding transition sentences between paragraphs would also help the reader follow your reasoning."
  }

  if (query.toLowerCase().includes("format")) {
    return "The formatting looks good. For academic writing, ensure consistent citation style throughout. Consider using numbered lists for sequential processes and bullet points for non-sequential items. Tables could be used to present comparative data more effectively."
  }

  if (query.toLowerCase().includes("export") || query.toLowerCase().includes("docx")) {
    return "You can export your document to DOCX format by clicking on the 'DOCX' tab and then the 'Generate DOCX' button. Once generated, you can download the file or open it in a new tab."
  }

  if (
    query.toLowerCase().includes("metadata") ||
    query.toLowerCase().includes("title") ||
    query.toLowerCase().includes("author") ||
    query.toLowerCase().includes("keyword") ||
    query.toLowerCase().includes("reference")
  ) {
    const title = thesis.title || "Untitled Document"
    const authorCount = thesis.authors.filter(a => a.name).length || 0
    const keywordCount = thesis.keywords.filter(k => k.value).length || 0
    const referenceCount = thesis.references.filter(r => r.citation).length || 0

    return `Your document "${title}" has ${authorCount} author(s), ${keywordCount} keyword(s), and ${referenceCount} reference(s). You can edit this metadata in the Metadata tab. Adding comprehensive metadata helps with document organization and searchability.`
  }

  return `I've analyzed your document which contains ${thesis.content.length} characters and ${
    thesis.content.split("\n").length
  } lines. How else can I assist you with your writing?`
}
