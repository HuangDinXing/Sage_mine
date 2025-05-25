export interface Author {
  id: string
  name: string
  email: string
}

export const createAuthor = (name = "", email = ""): Author => ({
  id: crypto.randomUUID(),
  name,
  email,
})
