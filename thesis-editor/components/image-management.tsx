"use client"

import type React from "react"
import { useState, useRef, useCallback } from "react"

import { motion, AnimatePresence } from "framer-motion"
import { Copy, ImageIcon, Upload, Link2, Sparkles, Loader2, Check, Edit, Save } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardFooter } from "@/components/ui/card"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Textarea } from "@/components/ui/textarea"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"
import { useToast } from "@/hooks/use-toast"

export interface ManagedImage {
  id: string
  src: string
  alt: string
  type: "upload" | "url" | "ai"
  timestamp: Date
}

interface ImageManagementProps {
  images: ManagedImage[]
  onAddImage: (image: ManagedImage) => void
  onInsertImage: (markdownText: string) => void
  onUpdateImage?: (id: string, updates: Partial<ManagedImage>) => void
  fullPage?: boolean
}

export function ImageManagement({
  images,
  onAddImage,
  onInsertImage,
  onUpdateImage,
  fullPage = false,
}: ImageManagementProps) {
  const [open, setOpen] = useState(false)
  const [uploadDialogOpen, setUploadDialogOpen] = useState(false)
  const [aiDialogOpen, setAiDialogOpen] = useState(false)
  const [imageUrl, setImageUrl] = useState("")
  const [imageAlt, setImageAlt] = useState("")
  const [uploadedFile, setUploadedFile] = useState<File | null>(null)
  const [uploadPreview, setUploadPreview] = useState<string | null>(null)
  const [aiPrompt, setAiPrompt] = useState("")
  const [aiImageType, setAiImageType] = useState("illustration")
  const [isGenerating, setIsGenerating] = useState(false)
  const [copiedId, setCopiedId] = useState<string | null>(null)
  const [editingImageId, setEditingImageId] = useState<string | null>(null)
  const [editedImageName, setEditedImageName] = useState("")
  const editInputRef = useRef<HTMLInputElement>(null)
  const { toast } = useToast()

  const handleUrlInsert = async () => {
    if (imageUrl) {
      setIsGenerating(true)
      try {
        // 模擬API調用
        await new Promise(resolve => setTimeout(resolve, 800))

        const newImage: ManagedImage = {
          id: Date.now().toString(),
          src: imageUrl,
          alt: imageAlt || "Image",
          type: "url",
          timestamp: new Date(),
        }
        onAddImage(newImage)
        resetUrlForm()
        setUploadDialogOpen(false)
        toast({
          title: "Image added",
          description: "The image has been added to your collection.",
        })
      } catch (error) {
        toast({
          title: "Error",
          description: "Failed to add image",
          variant: "destructive",
        })
      } finally {
        setIsGenerating(false)
      }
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

  const handleFileInsert = async () => {
    if (uploadPreview) {
      setIsGenerating(true)
      try {
        // 模擬API調用
        await new Promise(resolve => setTimeout(resolve, 800))

        const newImage: ManagedImage = {
          id: Date.now().toString(),
          src: uploadPreview,
          alt: imageAlt || uploadedFile?.name || "Uploaded image",
          type: "upload",
          timestamp: new Date(),
        }
        onAddImage(newImage)
        resetUploadForm()
        setUploadDialogOpen(false)
        toast({
          title: "Image added",
          description: "The image has been added to your collection.",
        })
      } catch (error) {
        toast({
          title: "Error",
          description: "Failed to add image",
          variant: "destructive",
        })
      } finally {
        setIsGenerating(false)
      }
    }
  }

  const handleAiGenerate = async () => {
    if (aiPrompt) {
      setIsGenerating(true)

      try {
        // 使用API生成圖片
        const response = await fetch("/api/images/generate", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ prompt: aiPrompt, imageType: aiImageType }),
        })

        if (!response.ok) {
          throw new Error("Failed to generate image")
        }

        const data = await response.json()

        const newImage: ManagedImage = {
          id: Date.now().toString(),
          src: data.imageUrl,
          alt: data.alt || `AI generated ${aiImageType}: ${aiPrompt}`,
          type: "ai",
          timestamp: new Date(),
        }

        onAddImage(newImage)
        resetAiForm()
        setAiDialogOpen(false)
        toast({
          title: "Image generated",
          description: "The AI-generated image has been added to your collection.",
        })
      } catch (error) {
        toast({
          title: "Error",
          description: "Failed to generate image",
          variant: "destructive",
        })
      } finally {
        setIsGenerating(false)
      }
    }
  }

  const copyMarkdown = (image: ManagedImage) => {
    const markdownText = `![${image.alt}](${image.src})`
    navigator.clipboard.writeText(markdownText)
    setCopiedId(image.id)
    setTimeout(() => setCopiedId(null), 2000)
    toast({
      title: "Copied to clipboard",
      description: "The markdown for this image has been copied to your clipboard.",
    })
  }

  const insertImage = (image: ManagedImage) => {
    const markdownText = `![${image.alt}](${image.src})`
    onInsertImage(markdownText)
    setOpen(false)
    toast({
      title: "Image inserted",
      description: "The image has been inserted into your document.",
    })
  }

  const startEditingImageName = useCallback((image: ManagedImage) => {
    setEditingImageId(image.id)
    setEditedImageName(image.alt)
    // 聚焦到輸入框
    setTimeout(() => {
      if (editInputRef.current) {
        editInputRef.current.focus()
      }
    }, 0)
  }, [])

  const saveImageName = useCallback(
    async (imageId: string) => {
      if (!onUpdateImage) return

      try {
        // 模擬API調用
        await new Promise(resolve => setTimeout(resolve, 300))

        onUpdateImage(imageId, { alt: editedImageName })
        setEditingImageId(null)
        toast({
          title: "Image updated",
          description: "The image name has been updated.",
        })
      } catch (error) {
        toast({
          title: "Error",
          description: "Failed to update image name",
          variant: "destructive",
        })
      }
    },
    [editedImageName, onUpdateImage, toast]
  )

  const resetUrlForm = () => {
    setImageUrl("")
    setImageAlt("")
  }

  const resetUploadForm = () => {
    setUploadedFile(null)
    setUploadPreview(null)
    setImageAlt("")
  }

  const resetAiForm = () => {
    setAiPrompt("")
    setAiImageType("illustration")
  }

  // 渲染圖片卡片
  const renderImageCard = (image: ManagedImage) => {
    const isEditing = editingImageId === image.id

    return (
      <motion.div
        key={image.id}
        animate={{ opacity: 1, scale: 1 }}
        initial={{ opacity: 0, scale: 0.9 }}
        transition={{ duration: 0.3 }}
      >
        <Card className="overflow-hidden">
          <div className="flex h-[150px] items-center justify-center bg-muted/20 p-2">
            <img
              alt={image.alt}
              className="max-h-full max-w-full object-contain"
              src={image.src || "/placeholder.svg"}
              onError={e => {
                e.currentTarget.src = "/placeholder.svg?height=150&width=250"
              }}
            />
          </div>
          <CardContent className="p-3">
            {isEditing ? (
              <div className="flex items-center gap-2">
                <Input
                  ref={editInputRef}
                  className="text-sm"
                  value={editedImageName}
                  onChange={e => setEditedImageName(e.target.value)}
                  onKeyDown={e => {
                    if (e.key === "Enter") {
                      saveImageName(image.id)
                    } else if (e.key === "Escape") {
                      setEditingImageId(null)
                    }
                  }}
                />
                <TooltipProvider>
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <Button
                        className="h-8 w-8"
                        size="icon"
                        variant="ghost"
                        onClick={async () => await saveImageName(image.id)}
                      >
                        <Save className="h-4 w-4" />
                      </Button>
                    </TooltipTrigger>
                    <TooltipContent>
                      <p>Save</p>
                    </TooltipContent>
                  </Tooltip>
                </TooltipProvider>
              </div>
            ) : (
              <div className="flex items-center justify-between">
                <div className="truncate text-sm font-medium" title={image.alt}>
                  {image.alt || "Untitled image"}
                </div>
                <TooltipProvider>
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <Button
                        className="ml-2 h-6 w-6"
                        size="icon"
                        variant="ghost"
                        onClick={() => startEditingImageName(image)}
                      >
                        <Edit className="h-3 w-3" />
                      </Button>
                    </TooltipTrigger>
                    <TooltipContent>
                      <p>Edit name</p>
                    </TooltipContent>
                  </Tooltip>
                </TooltipProvider>
              </div>
            )}
            <div className="mt-1 flex items-center gap-1 text-xs text-muted-foreground">
              {image.type === "upload" && <Upload className="h-3 w-3" />}
              {image.type === "url" && <Link2 className="h-3 w-3" />}
              {image.type === "ai" && <Sparkles className="h-3 w-3" />}
              <span>
                {image.type === "upload"
                  ? "Uploaded"
                  : image.type === "url"
                    ? "URL"
                    : "AI Generated"}
              </span>
              <span className="mx-1">•</span>
              <span>{image.timestamp.toLocaleDateString()}</span>
            </div>
          </CardContent>
          <CardFooter className="flex justify-between p-3 pt-0">
            <TooltipProvider>
              <Tooltip>
                <TooltipTrigger asChild>
                  <Button
                    className="h-8 px-2"
                    size="sm"
                    variant="ghost"
                    onClick={() => copyMarkdown(image)}
                  >
                    {copiedId === image.id ? (
                      <Check className="mr-1 h-4 w-4" />
                    ) : (
                      <Copy className="mr-1 h-4 w-4" />
                    )}
                    Copy MD
                  </Button>
                </TooltipTrigger>
                <TooltipContent>
                  <p>Copy markdown</p>
                </TooltipContent>
              </Tooltip>
            </TooltipProvider>
            <Button className="h-8" size="sm" variant="default" onClick={() => insertImage(image)}>
              Insert
            </Button>
          </CardFooter>
        </Card>
      </motion.div>
    )
  }

  // 如果在全頁模式，渲染完整的圖片管理界面
  if (fullPage) {
    return (
      <>
        <div className="mb-4 flex items-center justify-between">
          <div className="text-sm text-muted-foreground">
            {images.length} image{images.length !== 1 ? "s" : ""} in your collection
          </div>
          <div className="flex gap-2">
            <Button size="sm" variant="outline" onClick={() => setUploadDialogOpen(true)}>
              <Upload className="mr-2 h-4 w-4" />
              Add Image
            </Button>
            <Button size="sm" variant="outline" onClick={() => setAiDialogOpen(true)}>
              <Sparkles className="mr-2 h-4 w-4" />
              Generate Image
            </Button>
          </div>
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
          <AnimatePresence>
            {images.length === 0 ? (
              <motion.div
                animate={{ opacity: 1 }}
                className="col-span-full flex h-[300px] flex-col items-center justify-center text-muted-foreground"
                initial={{ opacity: 0 }}
              >
                <ImageIcon className="mb-4 h-16 w-16" />
                <p>No images in your collection yet</p>
                <p className="mt-2 text-sm">Add images using the buttons above</p>
              </motion.div>
            ) : (
              images.map(image => renderImageCard(image))
            )}
          </AnimatePresence>
        </div>

        {/* Add Image Dialog */}
        <Dialog open={uploadDialogOpen} onOpenChange={setUploadDialogOpen}>
          <DialogContent className="sm:max-w-[500px]">
            <DialogHeader>
              <DialogTitle>Add Image</DialogTitle>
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
                  <Button
                    disabled={isGenerating}
                    variant="outline"
                    onClick={() => setUploadDialogOpen(false)}
                  >
                    Cancel
                  </Button>
                  <Button disabled={!imageUrl || isGenerating} onClick={handleUrlInsert}>
                    {isGenerating ? (
                      <>
                        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                        Adding...
                      </>
                    ) : (
                      "Add Image"
                    )}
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
                  <Button
                    disabled={isGenerating}
                    variant="outline"
                    onClick={() => setUploadDialogOpen(false)}
                  >
                    Cancel
                  </Button>
                  <Button disabled={!uploadPreview || isGenerating} onClick={handleFileInsert}>
                    {isGenerating ? (
                      <>
                        <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                        Adding...
                      </>
                    ) : (
                      "Add Image"
                    )}
                  </Button>
                </div>
              </TabsContent>
            </Tabs>
          </DialogContent>
        </Dialog>

        {/* AI Image Generation Dialog */}
        <Dialog open={aiDialogOpen} onOpenChange={setAiDialogOpen}>
          <DialogContent className="sm:max-w-[500px]">
            <DialogHeader>
              <DialogTitle>Generate Image with AI</DialogTitle>
            </DialogHeader>
            <div className="space-y-4 py-4">
              <div className="space-y-2">
                <Label htmlFor="ai-image-type">Image Type</Label>
                <select
                  className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
                  id="ai-image-type"
                  value={aiImageType}
                  onChange={e => setAiImageType(e.target.value)}
                >
                  <option value="illustration">Illustration</option>
                  <option value="flowchart">Flowchart</option>
                  <option value="diagram">Diagram</option>
                  <option value="chart">Chart</option>
                  <option value="icon">Icon</option>
                  <option value="logo">Logo</option>
                </select>
              </div>
              <div className="space-y-2">
                <Label htmlFor="ai-prompt">Prompt</Label>
                <Textarea
                  className="min-h-[100px]"
                  id="ai-prompt"
                  placeholder={`Describe the ${aiImageType} you want to generate...`}
                  value={aiPrompt}
                  onChange={e => setAiPrompt(e.target.value)}
                />
              </div>
              <div className="mt-4 flex justify-end gap-2">
                <Button
                  disabled={isGenerating}
                  variant="outline"
                  onClick={() => setAiDialogOpen(false)}
                >
                  Cancel
                </Button>
                <Button disabled={!aiPrompt || isGenerating} onClick={handleAiGenerate}>
                  {isGenerating ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Generating...
                    </>
                  ) : (
                    <>
                      <Sparkles className="mr-2 h-4 w-4" />
                      Generate Image
                    </>
                  )}
                </Button>
              </div>
            </div>
          </DialogContent>
        </Dialog>
      </>
    )
  }

  // 默認對話框式圖片管理，用於工具欄
  return (
    <>
      <Dialog open={open} onOpenChange={setOpen}>
        <DialogTrigger asChild>
          <Button className="flex items-center gap-2" size="sm" variant="ghost">
            <ImageIcon className="h-4 w-4" />
            Image Management
          </Button>
        </DialogTrigger>
        <DialogContent className="flex max-h-[80vh] flex-col sm:max-w-[700px]">
          <DialogHeader>
            <DialogTitle>Image Management</DialogTitle>
          </DialogHeader>

          <div className="my-4 flex items-center justify-between">
            <div className="text-sm text-muted-foreground">
              {images.length} image{images.length !== 1 ? "s" : ""} in your collection
            </div>
            <div className="flex gap-2">
              <Button size="sm" variant="outline" onClick={() => setUploadDialogOpen(true)}>
                <Upload className="mr-2 h-4 w-4" />
                Add Image
              </Button>
              <Button size="sm" variant="outline" onClick={() => setAiDialogOpen(true)}>
                <Sparkles className="mr-2 h-4 w-4" />
                Generate Image
              </Button>
            </div>
          </div>

          <ScrollArea className="flex-1 pr-4">
            <AnimatePresence>
              {images.length === 0 ? (
                <motion.div
                  animate={{ opacity: 1 }}
                  className="flex h-[300px] flex-col items-center justify-center text-muted-foreground"
                  initial={{ opacity: 0 }}
                >
                  <ImageIcon className="mb-4 h-16 w-16" />
                  <p>No images in your collection yet</p>
                  <p className="mt-2 text-sm">Add images using the buttons above</p>
                </motion.div>
              ) : (
                <div className="grid grid-cols-2 gap-4">
                  {images.map(image => renderImageCard(image))}
                </div>
              )}
            </AnimatePresence>
          </ScrollArea>
        </DialogContent>
      </Dialog>

      {/* Add Image Dialog */}
      <Dialog open={uploadDialogOpen} onOpenChange={setUploadDialogOpen}>
        <DialogContent className="sm:max-w-[500px]">
          <DialogHeader>
            <DialogTitle>Add Image</DialogTitle>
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
                <Button
                  disabled={isGenerating}
                  variant="outline"
                  onClick={() => setUploadDialogOpen(false)}
                >
                  Cancel
                </Button>
                <Button disabled={!imageUrl || isGenerating} onClick={handleUrlInsert}>
                  {isGenerating ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Adding...
                    </>
                  ) : (
                    "Add Image"
                  )}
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
                <Button
                  disabled={isGenerating}
                  variant="outline"
                  onClick={() => setUploadDialogOpen(false)}
                >
                  Cancel
                </Button>
                <Button disabled={!uploadPreview || isGenerating} onClick={handleFileInsert}>
                  {isGenerating ? (
                    <>
                      <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                      Adding...
                    </>
                  ) : (
                    "Add Image"
                  )}
                </Button>
              </div>
            </TabsContent>
          </Tabs>
        </DialogContent>
      </Dialog>

      {/* AI Image Generation Dialog */}
      <Dialog open={aiDialogOpen} onOpenChange={setAiDialogOpen}>
        <DialogContent className="sm:max-w-[500px]">
          <DialogHeader>
            <DialogTitle>Generate Image with AI</DialogTitle>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="ai-image-type">Image Type</Label>
              <select
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
                id="ai-image-type"
                value={aiImageType}
                onChange={e => setAiImageType(e.target.value)}
              >
                <option value="illustration">Illustration</option>
                <option value="flowchart">Flowchart</option>
                <option value="diagram">Diagram</option>
                <option value="chart">Chart</option>
                <option value="icon">Icon</option>
                <option value="logo">Logo</option>
              </select>
            </div>
            <div className="space-y-2">
              <Label htmlFor="ai-prompt">Prompt</Label>
              <Textarea
                className="min-h-[100px]"
                id="ai-prompt"
                placeholder={`Describe the ${aiImageType} you want to generate...`}
                value={aiPrompt}
                onChange={e => setAiPrompt(e.target.value)}
              />
            </div>
            <div className="mt-4 flex justify-end gap-2">
              <Button
                disabled={isGenerating}
                variant="outline"
                onClick={() => setAiDialogOpen(false)}
              >
                Cancel
              </Button>
              <Button disabled={!aiPrompt || isGenerating} onClick={handleAiGenerate}>
                {isGenerating ? (
                  <>
                    <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                    Generating...
                  </>
                ) : (
                  <>
                    <Sparkles className="mr-2 h-4 w-4" />
                    Generate Image
                  </>
                )}
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </>
  )
}
