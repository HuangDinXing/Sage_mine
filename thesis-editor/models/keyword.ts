export interface Keyword {
  id: string
  value: string
}

export const createKeyword = (value = ""): Keyword => ({
  id: crypto.randomUUID(),
  value,
})
