import { NextResponse } from "next/server"

interface Author {
  id: string
  name: string
  email: string
}

interface DocumentMetadata {
  title: string
  authors: Author[]
  keywords: string[]
  references: string[]
}

export async function POST(request: Request) {
  try {
    const { prompt, type } = await request.json()

    // Simulate processing delay
    await new Promise(resolve => setTimeout(resolve, 1000))

    let generatedMetadata: Partial<DocumentMetadata> = {}

    // Generate different metadata based on type
    switch (type) {
      case "title":
        generatedMetadata = {
          title: generateTitle(prompt),
        }
        break
      case "authors":
        generatedMetadata = {
          authors: generateAuthors(prompt),
        }
        break
      case "keywords":
        generatedMetadata = {
          keywords: generateKeywords(prompt),
        }
        break
      case "references":
        generatedMetadata = {
          references: generateReferences(prompt),
        }
        break
      case "all":
        generatedMetadata = {
          title: generateTitle(prompt),
          authors: generateAuthors(prompt),
          keywords: generateKeywords(prompt),
          references: generateReferences(prompt),
        }
        break
    }

    return NextResponse.json({ metadata: generatedMetadata })
  } catch (error) {
    console.error("Error generating metadata:", error)
    return NextResponse.json({ error: "Failed to generate metadata" }, { status: 500 })
  }
}

// Simulated AI functions
function generateTitle(text: string): string {
  // In a real app, this would call an AI API
  const words = text.split(" ")
  const titleWords = words
    .filter((_, i) => i % 2 === 0 || i < 8)
    .map(w => w.charAt(0).toUpperCase() + w.slice(1))
  return titleWords.join(" ")
}

function generateAuthors(text: string): Author[] {
  // Simulate extracting author names from text
  const names = ["John Smith", "Maria Garcia", "Wei Zhang", "Aisha Patel", "Carlos Rodriguez"]
  const domains = ["university.edu", "research.org", "institute.ac"]

  // Pick 1-3 random authors based on text length
  const count = Math.min(3, Math.max(1, Math.floor(text.length / 50)))
  const authors: Author[] = []

  for (let i = 0; i < count; i++) {
    const name = names[Math.floor(Math.random() * names.length)]
    const domain = domains[Math.floor(Math.random() * domains.length)]
    const email = `${name.toLowerCase().replace(" ", ".")}@${domain}`

    authors.push({
      id: Date.now().toString() + i,
      name,
      email,
    })
  }

  return authors
}

function generateKeywords(text: string): string[] {
  // Extract potential keywords from text
  const words = text.toLowerCase().split(/\s+/)
  const commonWords = new Set([
    "the",
    "and",
    "of",
    "to",
    "a",
    "in",
    "for",
    "is",
    "on",
    "that",
    "by",
    "this",
    "with",
    "i",
    "you",
    "it",
  ])

  // Filter out common words and short words
  const potentialKeywords = words.filter(
    word => !commonWords.has(word) && word.length > 3 && /^[a-z]+$/.test(word)
  )

  // Get unique keywords
  const uniqueKeywords = Array.from(new Set(potentialKeywords))

  // Return 3-5 keywords
  return uniqueKeywords
    .sort(() => 0.5 - Math.random())
    .slice(0, Math.min(5, Math.max(3, Math.floor(text.length / 40))))
}

function generateReferences(text: string): string[] {
  // Generate fake academic references
  const journals = [
    "Journal of Academic Research",
    "International Review of Science",
    "Quarterly Journal of Technology",
    "Advances in Modern Research",
    "Contemporary Studies Review",
  ]

  const years = [2018, 2019, 2020, 2021, 2022, 2023]
  const volumes = [10, 15, 22, 30, 42, 55]
  const issues = [1, 2, 3, 4]
  const pages = ["12-24", "101-115", "223-240", "45-67", "332-350"]

  // Generate 1-3 references based on text length
  const count = Math.min(3, Math.max(1, Math.floor(text.length / 60)))
  const references: string[] = []

  for (let i = 0; i < count; i++) {
    const authors = generateAuthors(text + i)
      .map(a => a.name)
      .join(", ")
    const year = years[Math.floor(Math.random() * years.length)]
    const title = generateTitle(`${text}reference${i}`)
    const journal = journals[Math.floor(Math.random() * journals.length)]
    const volume = volumes[Math.floor(Math.random() * volumes.length)]
    const issue = issues[Math.floor(Math.random() * issues.length)]
    const page = pages[Math.floor(Math.random() * pages.length)]

    references.push(`${authors} (${year}). ${title}. ${journal}, ${volume}(${issue}), ${page}.`)
  }

  return references
}
