import { NextResponse } from "next/server"

export async function GET() {
  try {
    // In a real app, you would have a sample DOCX file stored in your project
    // For this demo, we'll redirect to a publicly available sample DOCX
    return NextResponse.redirect("https://filesamples.com/samples/document/docx/sample1.docx")
  } catch (error) {
    console.error("Error serving sample DOCX:", error)
    return NextResponse.json(
      { error: error instanceof Error ? error.message : "Failed to serve sample DOCX" },
      { status: 500 }
    )
  }
}
