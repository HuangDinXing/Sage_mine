"use client"

import { createImage } from "@/lib/factories"
import type { Image, ImageType } from "@/types"
import { create } from "zustand"
import { persist } from "zustand/middleware"

export interface ImageState {
  images: Image[]
  addImage: (src: string, alt: string, type: ImageType) => void
  updateImage: (id: string, updates: Partial<Image>) => void
  removeImage: (id: string) => void
}

// Default image for demonstration
const DEFAULT_IMAGES: Image[] = [
  {
    id: "default-1",
    src: "https://placeholder.svg?height=100&width=200",
    alt: "Example image",
    type: "url",
    timestamp: new Date(),
  },
]

export const useImageStore = create<ImageState>()(
  persist(
    set => ({
      images: DEFAULT_IMAGES,

      addImage: (src, alt, type) => {
        set(state => ({
          images: [...state.images, createImage(src, alt, type)],
        }))
      },

      updateImage: (id, updates) => {
        set(state => ({
          images: state.images.map(image => (image.id === id ? { ...image, ...updates } : image)),
        }))
      },

      removeImage: id => {
        set(state => ({
          images: state.images.filter(image => image.id !== id),
        }))
      },
    }),
    {
      name: "image-storage",
    }
  )
)
