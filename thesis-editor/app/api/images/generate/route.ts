import { NextResponse } from "next/server"

export async function POST(request: Request) {
  try {
    const { prompt, imageType } = await request.json()

    // Simulate processing delay
    await new Promise(resolve => setTimeout(resolve, 2000))

    // Generate a placeholder image with the prompt as text
    const placeholderWidth = 500
    const placeholderHeight = 300
    const placeholderUrl = `/placeholder.svg?height=${placeholderHeight}&width=${placeholderWidth}&text=${encodeURIComponent(prompt)}`

    return NextResponse.json({
      imageUrl: placeholderUrl,
      alt: `AI generated ${imageType}: ${prompt}`,
    })
  } catch (error) {
    console.error("Error generating image:", error)
    return NextResponse.json({ error: "Failed to generate image" }, { status: 500 })
  }
}
