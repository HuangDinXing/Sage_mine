export type ImageType = "upload" | "url" | "ai"

export interface Image {
  id: string
  src: string
  alt: string
  type: ImageType
  timestamp: Date
}

export const createImage = (src: string, alt: string, type: ImageType): Image => ({
  id: crypto.randomUUID(),
  src,
  alt,
  type,
  timestamp: new Date(),
})
