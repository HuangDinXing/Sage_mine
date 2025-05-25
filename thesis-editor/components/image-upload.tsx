"use client"

import type React from "react"
import { useState } from "react"

import { ImageIcon, Upload, Link2 } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"

interface ImageUploadProps {
  onImageInsert: (markdownText: string) => void
}

export function ImageUpload({ onImageInsert }: ImageUploadProps) {
  const [open, setOpen] = useState(false)
  const [imageUrl, setImageUrl] = useState("")
  const [imageAlt, setImageAlt] = useState("")
  const [uploadedFile, setUploadedFile] = useState<File | null>(null)
  const [uploadPreview, setUploadPreview] = useState<string | null>(null)

  const handleUrlInsert = () => {
    if (imageUrl) {
      const markdownText = `![${imageAlt || "Image"}](${imageUrl})`
      onImageInsert(markdownText)
      resetAndClose()
    }
  }

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (file) {
      setUploadedFile(file)
      const reader = new FileReader()
      reader.onload = e => {
        setUploadPreview(e.target?.result as string)
      }
      reader.readAsDataURL(file)
    }
  }

  const handleFileInsert = () => {
    if (uploadPreview) {
      // In a real app, you would upload the file to a server and get a URL
      // For this demo, we'll use the data URL directly
      const markdownText = `![${imageAlt || uploadedFile?.name || "Uploaded image"}](${uploadPreview})`
      onImageInsert(markdownText)
      resetAndClose()
    }
  }

  const resetAndClose = () => {
    setImageUrl("")
    setImageAlt("")
    setUploadedFile(null)
    setUploadPreview(null)
    setOpen(false)
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button size="icon" title="Insert Image" variant="ghost">
          <ImageIcon className="h-4 w-4" />
          <span className="sr-only">Insert Image</span>
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle>Insert Image</DialogTitle>
        </DialogHeader>
        <Tabs className="mt-4" defaultValue="url">
          <TabsList className="grid w-full grid-cols-2">
            <TabsTrigger value="url">
              <Link2 className="mr-2 h-4 w-4" />
              Image URL
            </TabsTrigger>
            <TabsTrigger value="upload">
              <Upload className="mr-2 h-4 w-4" />
              Upload Image
            </TabsTrigger>
          </TabsList>
          <TabsContent className="space-y-4 py-4" value="url">
            <div className="space-y-2">
              <Label htmlFor="image-url">Image URL</Label>
              <Input
                id="image-url"
                placeholder="https://example.com/image.jpg"
                value={imageUrl}
                onChange={e => setImageUrl(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="image-alt">Alt Text</Label>
              <Input
                id="image-alt"
                placeholder="Description of the image"
                value={imageAlt}
                onChange={e => setImageAlt(e.target.value)}
              />
            </div>
            {imageUrl ? (
              <div className="mt-4 flex max-h-[200px] items-center justify-center overflow-hidden rounded-md border p-2">
                <img
                  alt={imageAlt || "Preview"}
                  className="max-h-[180px] max-w-full object-contain"
                  src={imageUrl || "/placeholder.svg"}
                  onError={e => {
                    e.currentTarget.src = "/placeholder.svg?height=180&width=320"
                  }}
                />
              </div>
            ) : null}
            <div className="mt-4 flex justify-end gap-2">
              <Button variant="outline" onClick={resetAndClose}>
                Cancel
              </Button>
              <Button disabled={!imageUrl} onClick={handleUrlInsert}>
                Insert Image
              </Button>
            </div>
          </TabsContent>
          <TabsContent className="space-y-4 py-4" value="upload">
            <div className="space-y-2">
              <Label htmlFor="image-upload">Upload Image</Label>
              <Input
                accept="image/*"
                className="cursor-pointer"
                id="image-upload"
                type="file"
                onChange={handleFileUpload}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="upload-alt">Alt Text</Label>
              <Input
                id="upload-alt"
                placeholder="Description of the image"
                value={imageAlt}
                onChange={e => setImageAlt(e.target.value)}
              />
            </div>
            {uploadPreview ? (
              <div className="mt-4 flex max-h-[200px] items-center justify-center overflow-hidden rounded-md border p-2">
                <img
                  alt={imageAlt || "Preview"}
                  className="max-h-[180px] max-w-full object-contain"
                  src={uploadPreview || "/placeholder.svg"}
                />
              </div>
            ) : null}
            <div className="mt-4 flex justify-end gap-2">
              <Button variant="outline" onClick={resetAndClose}>
                Cancel
              </Button>
              <Button disabled={!uploadPreview} onClick={handleFileInsert}>
                Insert Image
              </Button>
            </div>
          </TabsContent>
        </Tabs>
      </DialogContent>
    </Dialog>
  )
}
