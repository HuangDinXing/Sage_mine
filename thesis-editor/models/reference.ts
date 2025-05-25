export interface Reference {
  id: string
  citation: string
}

export const createReference = (citation = ""): Reference => ({
  id: crypto.randomUUID(),
  citation,
})
