"use client"

import { useState } from "react"

import { Loader2, Sparkles } from "lucide-react"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { Textarea } from "@/components/ui/textarea"
import type { DocumentMetadata } from "@/config/app-config"
import { useToast } from "@/hooks/use-toast"

interface AIMetadataGeneratorProps {
  onMetadataGenerated: (metadata: Partial<DocumentMetadata>) => void
  type: "title" | "authors" | "keywords" | "references" | "all"
}

export const AIMetadataGenerator = ({ onMetadataGenerated, type }: AIMetadataGeneratorProps) => {
  const [open, setOpen] = useState(false)
  const [prompt, setPrompt] = useState("")
  const [isProcessing, setIsProcessing] = useState(false)
  const { toast } = useToast()

  const handleGenerate = async () => {
    if (!prompt.trim()) return

    setIsProcessing(true)

    try {
      const response = await fetch("/api/ai/generate-metadata", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ prompt, type }),
      })

      if (!response.ok) {
        throw new Error("Failed to generate metadata")
      }

      const data = await response.json()
      onMetadataGenerated(data.metadata)

      setOpen(false)
      setPrompt("")

      toast({
        title: "Metadata generated",
        description: "AI has generated metadata based on your input.",
      })
    } catch (error) {
      console.error("Error generating metadata:", error)
      toast({
        title: "Error",
        description: "Failed to generate metadata. Please try again.",
        variant: "destructive",
      })
    } finally {
      setIsProcessing(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button className="h-8 w-8 text-primary" size="icon" variant="ghost">
          <Sparkles className="h-4 w-4" />
          <span className="sr-only">Generate with AI</span>
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-[500px]">
        <DialogHeader>
          <DialogTitle>Generate with AI</DialogTitle>
        </DialogHeader>
        <div className="space-y-4 py-4">
          <div className="space-y-2">
            <Textarea
              className="min-h-[150px]"
              placeholder="Enter text to generate metadata"
              value={prompt}
              onChange={e => setPrompt(e.target.value)}
            />
          </div>
          <div className="mt-4 flex justify-end gap-2">
            <Button disabled={isProcessing} variant="outline" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button disabled={!prompt.trim() || isProcessing} onClick={handleGenerate}>
              {isProcessing ? (
                <>
                  <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                  Processing...
                </>
              ) : (
                <>
                  <Sparkles className="mr-2 h-4 w-4" />
                  Generate with AI
                </>
              )}
            </Button>
          </div>
        </div>
      </DialogContent>
    </Dialog>
  )
}
