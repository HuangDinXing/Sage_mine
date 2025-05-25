import { NextResponse } from "next/server"

import type { Thesis } from "@/models/thesis"

export async function POST(request: Request) {
  try {
    const { thesis } = (await request.json()) as { thesis: Thesis }

    // Create a simple HTML representation of the thesis content
    const html = `
      <html>
        <head>
          <title>${thesis.title || "Untitled Document"}</title>
        </head>
        <body>
          <h1>${thesis.title || "Untitled Document"}</h1>
          <div>${thesis.content.replace(/\n/g, "<br>")}</div>
        </body>
      </html>
    `

    // Convert HTML to a simple base64 string
    // This is a simplified approach - in a real app, you would use a proper HTML-to-DOCX library
    const base64Content = Buffer.from(html).toString("base64")

    return NextResponse.json({
      docxBase64: base64Content,
      contentType: "text/html", // Indicate this is actually HTML content
    })
  } catch (error) {
    console.error("Error generating DOCX:", error)
    return NextResponse.json(
      {
        error: error instanceof Error ? error.message : "An unknown error occurred",
      },
      {
        status: 500,
      }
    )
  }
}
