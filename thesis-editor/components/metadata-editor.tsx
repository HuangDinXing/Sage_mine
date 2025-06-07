"use client"

import { useState } from "react"

import { GripVertical, MoveDown, MoveUp, Plus, Trash2 } from "lucide-react"

import { AIMetadataGenerator } from "@/components/ai-metadata-generator"
import { DraggableItem } from "@/components/draggable-item"
import {
  Accordion,
  AccordionContent,
  AccordionItem,
  AccordionTrigger,
} from "@/components/ui/accordion"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"
import { useThesisEditor } from "@/hooks/use-thesis-editor"

interface MetadataEditorProps {
  thesisEditorHook: ReturnType<typeof useThesisEditor>
}

export function MetadataEditor({ thesisEditorHook }: MetadataEditorProps) {
  const {
    thesis,
    setTitle,
    addAuthor,
    updateAuthor,
    removeAuthor,
    moveAuthor,
    addKeyword,
    updateKeyword,
    removeKeyword,
    moveKeyword,
    addReference,
    updateReference,
    removeReference,
    moveReference,
    reorderAuthors,
    reorderKeywords,
    reorderReferences,
  } = thesisEditorHook

  // Early return if no thesis
  if (!thesis) {
    return (
      <div className="h-full flex-1 overflow-auto p-4">
        <div className="mx-auto max-w-3xl space-y-6">
          <div className="text-center py-12">
            <p className="text-muted-foreground">No thesis loaded</p>
          </div>
        </div>
      </div>
    )
  }

  // For drag and drop state
  const [draggedItemType, setDraggedItemType] = useState<
    "authors" | "keywords" | "references" | null
  >(null)
  const [draggedItemIndex, setDraggedItemIndex] = useState<number | null>(null)
  const [dragOverItemIndex, setDragOverItemIndex] = useState<number | null>(null)

  // Drag and drop handlers
  const handleDragStart = (type: "authors" | "keywords" | "references", index: number) => {
    setDraggedItemType(type)
    setDraggedItemIndex(index)
  }

  const handleDragEnter = (index: number) => {
    setDragOverItemIndex(index)
  }

  const handleDragEnd = () => {
    if (
      draggedItemType &&
      draggedItemIndex !== null &&
      dragOverItemIndex !== null &&
      draggedItemIndex !== dragOverItemIndex
    ) {
      // Reorder the items based on type
      if (draggedItemType === "authors") {
        reorderAuthors(draggedItemIndex, dragOverItemIndex)
      } else if (draggedItemType === "keywords") {
        reorderKeywords(draggedItemIndex, dragOverItemIndex)
      } else if (draggedItemType === "references") {
        reorderReferences(draggedItemIndex, dragOverItemIndex)
      }
    }

    // Reset drag state
    setDraggedItemType(null)
    setDraggedItemIndex(null)
    setDragOverItemIndex(null)
  }

  // Handle AI metadata generation - convert from DocumentMetadata to Thesis format
  const handleMetadataGenerated = (generatedMetadata: Partial<any>) => {
    if (generatedMetadata.title) {
      setTitle(generatedMetadata.title)
    }

    // Convert authors from DocumentMetadata format to Thesis format
    if (generatedMetadata.authors) {
      // For now, we'll just handle the title
      // TODO: Implement proper conversion for authors, keywords, references
    }

    // Handle other metadata fields as needed
    // This would need to be expanded based on what the AI generator returns
  }

  return (
    <div className="h-full flex-1 overflow-auto p-4">
      <div className="mx-auto max-w-3xl space-y-6">
        {/* Title Setting with AI generation */}
        <div className="space-y-2">
          <div className="flex items-center justify-between">
            <Label htmlFor="title">Title</Label>
            <AIMetadataGenerator type="title" onMetadataGenerated={handleMetadataGenerated} />
          </div>
          <Input
            id="title"
            placeholder="Title"
            value={thesis.title}
            onChange={e => setTitle(e.target.value)}
          />
        </div>

        {/* Author Management with AI generation */}
        <Accordion collapsible defaultValue="authors" type="single">
          <AccordionItem value="authors">
            <div className="flex items-center justify-between">
              <AccordionTrigger className="flex-1">Authors</AccordionTrigger>
              <AIMetadataGenerator type="authors" onMetadataGenerated={handleMetadataGenerated} />
            </div>
            <AccordionContent>
              <div className="space-y-4">
                {thesis.authors.map((author, index) => (
                  <DraggableItem
                    key={author.id}
                    className="space-y-2 rounded-md border p-3"
                    draggedOver={draggedItemType === "authors" && dragOverItemIndex === index}
                    id={author.id}
                    index={index}
                    isDragging={draggedItemType === "authors" && draggedItemIndex === index}
                    onDragEnd={handleDragEnd}
                    onDragEnter={() => handleDragEnter(index)}
                    onDragStart={() => handleDragStart("authors", index)}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <GripVertical className="h-4 w-4 cursor-move text-muted-foreground" />
                        <span className="font-medium">Author {index + 1}</span>
                      </div>
                      <div className="flex gap-1">
                        <TooltipProvider>
                          <Tooltip>
                            <TooltipTrigger asChild>
                              <Button
                                disabled={index === 0}
                                size="icon"
                                variant="ghost"
                                onClick={() => moveAuthor(author.id, "up")}
                              >
                                <MoveUp className="h-4 w-4" />
                                <span className="sr-only">Move Up</span>
                              </Button>
                            </TooltipTrigger>
                            <TooltipContent>
                              <p>Move up</p>
                            </TooltipContent>
                          </Tooltip>
                        </TooltipProvider>

                        <TooltipProvider>
                          <Tooltip>
                            <TooltipTrigger asChild>
                              <Button
                                disabled={index === thesis.authors.length - 1}
                                size="icon"
                                variant="ghost"
                                onClick={() => moveAuthor(author.id, "down")}
                              >
                                <MoveDown className="h-4 w-4" />
                                <span className="sr-only">Move Down</span>
                              </Button>
                            </TooltipTrigger>
                            <TooltipContent>
                              <p>Move down</p>
                            </TooltipContent>
                          </Tooltip>
                        </TooltipProvider>

                        <TooltipProvider>
                          <Tooltip>
                            <TooltipTrigger asChild>
                              <Button
                                disabled={thesis.authors.length === 1}
                                size="icon"
                                variant="ghost"
                                onClick={() => removeAuthor(author.id)}
                              >
                                <Trash2 className="h-4 w-4" />
                                <span className="sr-only">Remove</span>
                              </Button>
                            </TooltipTrigger>
                            <TooltipContent>
                              <p>Remove author</p>
                            </TooltipContent>
                          </Tooltip>
                        </TooltipProvider>
                      </div>
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor={`author-name-${author.id}`}>Name</Label>
                      <Input
                        id={`author-name-${author.id}`}
                        placeholder="Name"
                        value={author.name}
                        onChange={e => updateAuthor(author.id, "name", e.target.value)}
                      />
                    </div>
                    <div className="space-y-2">
                      <Label htmlFor={`author-email-${author.id}`}>Email</Label>
                      <Input
                        id={`author-email-${author.id}`}
                        placeholder="author@example.com"
                        type="email"
                        value={author.email}
                        onChange={e => updateAuthor(author.id, "email", e.target.value)}
                      />
                    </div>
                  </DraggableItem>
                ))}
                <TooltipProvider>
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <Button className="w-full" variant="outline" onClick={addAuthor}>
                        <Plus className="mr-2 h-4 w-4" />
                        Add Author
                      </Button>
                    </TooltipTrigger>
                    <TooltipContent>
                      <p>Add a new author</p>
                    </TooltipContent>
                  </Tooltip>
                </TooltipProvider>
              </div>
            </AccordionContent>
          </AccordionItem>
        </Accordion>

        {/* Keyword Management with AI generation */}
        <Accordion collapsible defaultValue="keywords" type="single">
          <AccordionItem value="keywords">
            <div className="flex items-center justify-between">
              <AccordionTrigger className="flex-1">Keywords</AccordionTrigger>
              <AIMetadataGenerator type="keywords" onMetadataGenerated={handleMetadataGenerated} />
            </div>
            <AccordionContent>
              <div className="space-y-4">
                {thesis.keywords.map((keyword, index) => (
                  <DraggableItem
                    key={keyword.id}
                    draggedOver={draggedItemType === "keywords" && dragOverItemIndex === index}
                    id={`keyword-${index}`}
                    index={index}
                    isDragging={draggedItemType === "keywords" && draggedItemIndex === index}
                    onDragEnd={handleDragEnd}
                    onDragEnter={() => handleDragEnter(index)}
                    onDragStart={() => handleDragStart("keywords", index)}
                  >
                    <div className="flex items-center gap-2">
                      <GripVertical className="h-4 w-4 cursor-move text-muted-foreground" />
                      <Input
                        className="flex-1"
                        placeholder="Enter keyword"
                        value={keyword.name}
                        onChange={e => updateKeyword(keyword.id, e.target.value)}
                      />
                      <TooltipProvider>
                        <Tooltip>
                          <TooltipTrigger asChild>
                            <Button
                              disabled={index === 0}
                              size="icon"
                              variant="ghost"
                              onClick={() => moveKeyword(keyword.id, "up")}
                            >
                              <MoveUp className="h-4 w-4" />
                              <span className="sr-only">Move Up</span>
                            </Button>
                          </TooltipTrigger>
                          <TooltipContent>
                            <p>Move up</p>
                          </TooltipContent>
                        </Tooltip>
                      </TooltipProvider>
                      <TooltipProvider>
                        <Tooltip>
                          <TooltipTrigger asChild>
                            <Button
                              disabled={index === thesis.keywords.length - 1}
                              size="icon"
                              variant="ghost"
                              onClick={() => moveKeyword(keyword.id, "down")}
                            >
                              <MoveDown className="h-4 w-4" />
                              <span className="sr-only">Move Down</span>
                            </Button>
                          </TooltipTrigger>
                          <TooltipContent>
                            <p>Move down</p>
                          </TooltipContent>
                        </Tooltip>
                      </TooltipProvider>
                      <TooltipProvider>
                        <Tooltip>
                          <TooltipTrigger asChild>
                            <Button
                              disabled={thesis.keywords.length === 1}
                              size="icon"
                              variant="ghost"
                              onClick={() => removeKeyword(keyword.id)}
                            >
                              <Trash2 className="h-4 w-4" />
                              <span className="sr-only">Remove</span>
                            </Button>
                          </TooltipTrigger>
                          <TooltipContent>
                            <p>Remove keyword</p>
                          </TooltipContent>
                        </Tooltip>
                      </TooltipProvider>
                    </div>
                  </DraggableItem>
                ))}
                <TooltipProvider>
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <Button className="w-full" variant="outline" onClick={addKeyword}>
                        <Plus className="mr-2 h-4 w-4" />
                        Add Keyword
                      </Button>
                    </TooltipTrigger>
                    <TooltipContent>
                      <p>Add a new keyword</p>
                    </TooltipContent>
                  </Tooltip>
                </TooltipProvider>
              </div>
            </AccordionContent>
          </AccordionItem>
        </Accordion>

        {/* Reference Management with AI generation */}
        <Accordion collapsible defaultValue="references" type="single">
          <AccordionItem value="references">
            <div className="flex items-center justify-between">
              <AccordionTrigger className="flex-1">References</AccordionTrigger>
              <AIMetadataGenerator
                type="references"
                onMetadataGenerated={handleMetadataGenerated}
              />
            </div>
            <AccordionContent>
              <div className="space-y-4">
                {thesis.references.map((reference, index) => (
                  <DraggableItem
                    key={reference.id}
                    className="space-y-2"
                    draggedOver={draggedItemType === "references" && dragOverItemIndex === index}
                    id={`reference-${index}`}
                    index={index}
                    isDragging={draggedItemType === "references" && draggedItemIndex === index}
                    onDragEnd={handleDragEnd}
                    onDragEnter={() => handleDragEnter(index)}
                    onDragStart={() => handleDragStart("references", index)}
                  >
                    <div className="flex items-start gap-2">
                      <GripVertical className="mt-3 h-4 w-4 cursor-move text-muted-foreground" />
                      <Textarea
                        className="min-h-[80px] flex-1"
                        placeholder="Enter reference"
                        value={reference.cite_key}
                        onChange={e => updateReference(reference.id, e.target.value)}
                      />
                      <div className="flex flex-col gap-1">
                        <TooltipProvider>
                          <Tooltip>
                            <TooltipTrigger asChild>
                              <Button
                                disabled={index === 0}
                                size="icon"
                                variant="ghost"
                                onClick={() => moveReference(reference.id, "up")}
                              >
                                <MoveUp className="h-4 w-4" />
                                <span className="sr-only">Move Up</span>
                              </Button>
                            </TooltipTrigger>
                            <TooltipContent>
                              <p>Move up</p>
                            </TooltipContent>
                          </Tooltip>
                        </TooltipProvider>
                        <TooltipProvider>
                          <Tooltip>
                            <TooltipTrigger asChild>
                              <Button
                                disabled={index === thesis.references.length - 1}
                                size="icon"
                                variant="ghost"
                                onClick={() => moveReference(reference.id, "down")}
                              >
                                <MoveDown className="h-4 w-4" />
                                <span className="sr-only">Move Down</span>
                              </Button>
                            </TooltipTrigger>
                            <TooltipContent>
                              <p>Move down</p>
                            </TooltipContent>
                          </Tooltip>
                        </TooltipProvider>
                        <TooltipProvider>
                          <Tooltip>
                            <TooltipTrigger asChild>
                              <Button
                                disabled={thesis.references.length === 1}
                                size="icon"
                                variant="ghost"
                                onClick={() => removeReference(reference.id)}
                              >
                                <Trash2 className="h-4 w-4" />
                                <span className="sr-only">Remove</span>
                              </Button>
                            </TooltipTrigger>
                            <TooltipContent>
                              <p>Remove reference</p>
                            </TooltipContent>
                          </Tooltip>
                        </TooltipProvider>
                      </div>
                    </div>
                  </DraggableItem>
                ))}
                <TooltipProvider>
                  <Tooltip>
                    <TooltipTrigger asChild>
                      <Button className="w-full" variant="outline" onClick={addReference}>
                        <Plus className="mr-2 h-4 w-4" />
                        Add Reference
                      </Button>
                    </TooltipTrigger>
                    <TooltipContent>
                      <p>Add a new reference</p>
                    </TooltipContent>
                  </Tooltip>
                </TooltipProvider>
              </div>
            </AccordionContent>
          </AccordionItem>
        </Accordion>
      </div>
    </div>
  )
}
