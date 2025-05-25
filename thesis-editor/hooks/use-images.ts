"use client"

import { useState, useCallback } from "react"
import type { ManagedImage } from "@/config/app-config"
import { useToast } from "@/hooks/use-toast"

const DEFAULT_IMAGES: ManagedImage[] = [
  {
    id: "default-1",
    src: "https://placeholder.svg?height=100&width=200",
    alt: "Example image",
    type: "url",
    timestamp: new Date(),
  },
]

export function useImages(initialImages: ManagedImage[] = DEFAULT_IMAGES) {
  const [images, setImages] = useState<ManagedImage[]>(initialImages)
  const { toast } = useToast()

  const addImage = useCallback(
    (image: ManagedImage) => {
      setImages(prev => [...prev, image])
      toast({
        title: "Image added",
        description: "The image has been added to your collection.",
      })
    },
    [toast]
  )

  const removeImage = useCallback(
    (id: string) => {
      setImages(prev => prev.filter(image => image.id !== id))
      toast({
        title: "Image removed",
        description: "The image has been removed from your collection.",
      })
    },
    [toast]
  )

  const updateImage = useCallback((id: string, updates: Partial<ManagedImage>) => {
    setImages(prev => prev.map(image => (image.id === id ? { ...image, ...updates } : image)))
  }, [])

  return {
    images,
    addImage,
    removeImage,
    updateImage,
  }
}
