"use client"

import { useState } from "react"

import { formatDistanceToNow } from "date-fns"
import { FileText, Plus, Trash2 } from "lucide-react"

import Link from "next/link"
import { useRouter } from "next/navigation"

import { ThesisUpload } from "@/components/thesis/thesis-upload"
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "@/components/ui/alert-dialog"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { useThesisApi } from "@/hooks/use-thesis-api"
import { createEmptyThesis } from "@/lib/factories"

export function ThesisList() {
  const router = useRouter()
  const [deleteDialogOpen, setDeleteDialogOpen] = useState(false)
  const [thesisToDelete, setThesisToDelete] = useState<string | null>(null)
  const {
    thesisList,
    isListLoading,
    createThesis,
    deleteThesis,
    isCreateLoading,
    isDeleteLoading,
  } = useThesisApi()

  // Constants
  const CONTENT_PREVIEW_LENGTH = 100
  const MAX_VISIBLE_AUTHORS = 2
  const MAX_VISIBLE_KEYWORDS = 3
  const SKELETON_ITEMS_COUNT = 6

  const handleCreateThesis = async () => {
    const newThesis = createEmptyThesis()
    // Convert to API format
    const thesisCreate = {
      title: newThesis.title,
      content: newThesis.content,
      authors: newThesis.authors.map(author => ({ name: author.name, email: author.email })),
      keywords: newThesis.keywords.map(keyword => ({ name: keyword.name })),
      references: newThesis.references.map(ref => ({
        entry_type: "article",
        cite_key: ref.cite_key,
      })),
    }
    const success = await createThesis(thesisCreate)
    if (success && thesisList && thesisList.length > 0) {
      // Navigate to the newly created thesis
      const latestThesis = thesisList[thesisList.length - 1]
      router.push(`/thesis/${latestThesis.id}`)
    }
  }

  const handleDeleteThesis = async (thesisId: string) => {
    setThesisToDelete(thesisId)
    setDeleteDialogOpen(true)
  }

  const confirmDeleteThesis = async () => {
    if (thesisToDelete) {
      await deleteThesis(thesisToDelete)
      setDeleteDialogOpen(false)
      setThesisToDelete(null)
    }
  }

  const cancelDeleteThesis = () => {
    setDeleteDialogOpen(false)
    setThesisToDelete(null)
  }

  if (isListLoading) {
    return (
      <div className="container mx-auto py-8">
        <div className="mb-8 text-center">
          <h1 className="mb-2 text-3xl font-bold">My Thesis Collection</h1>
          <p className="text-muted-foreground">Loading your thesis documents...</p>
        </div>
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: SKELETON_ITEMS_COUNT }, (_, i) => (
            <Card key={`skeleton-item-${i}`} className="animate-pulse">
              <CardHeader>
                <div className="h-6 rounded bg-muted" />
                <div className="h-4 w-3/4 rounded bg-muted" />
              </CardHeader>
              <CardContent>
                <div className="space-y-2">
                  <div className="h-3 rounded bg-muted" />
                  <div className="h-3 w-5/6 rounded bg-muted" />
                  <div className="h-3 w-4/6 rounded bg-muted" />
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="container mx-auto space-y-6 py-8">
      {/* Header */}
      <div className="space-y-4 text-center">
        <h1 className="text-4xl font-bold tracking-tight">My Thesis Collection</h1>
        <p className="mx-auto max-w-2xl text-lg text-muted-foreground">
          Manage your academic papers, research documents, and thesis projects all in one place.
        </p>
        <div className="flex justify-center gap-3">
          <Button
            className="gap-2"
            disabled={isCreateLoading}
            size="lg"
            onClick={handleCreateThesis}
          >
            <Plus className="h-4 w-4" />
            {isCreateLoading ? "Creating..." : "Create New Thesis"}
          </Button>
          <ThesisUpload />
        </div>
      </div>

      {/* Thesis Grid */}
      {thesisList && thesisList.length > 0 ? (
        <>
          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {thesisList.map(thesis => (
              <div key={thesis.id} className="group relative">
                <Link href={`/thesis/${thesis.id}`}>
                  <Card className="h-full cursor-pointer transition-all duration-200 hover:scale-[1.02] hover:shadow-lg">
                    <CardHeader className="pb-3">
                      <div className="flex items-start justify-between">
                        <FileText className="h-8 w-8 flex-shrink-0 text-primary" />
                      </div>
                      <CardTitle className="line-clamp-2 text-lg leading-6">
                        {thesis.title || "Untitled Document"}
                      </CardTitle>
                      <CardDescription className="line-clamp-2">
                        {thesis.content
                          ? thesis.content
                              .replace(/[#*`[\]]/gu, "")
                              .substring(0, CONTENT_PREVIEW_LENGTH) +
                            (thesis.content.length > CONTENT_PREVIEW_LENGTH ? "..." : "")
                          : "No content yet..."}
                      </CardDescription>
                    </CardHeader>

                    <CardContent className="space-y-3 pt-0">
                      {/* Authors */}
                      {thesis.authors.length > 0 ? (
                        <div className="space-y-1">
                          <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
                            Authors
                          </p>
                          <div className="flex flex-wrap gap-1">
                            {thesis.authors.slice(0, MAX_VISIBLE_AUTHORS).map(author => (
                              <Badge key={author.id} className="text-xs" variant="secondary">
                                {author.name || "Unnamed Author"}
                              </Badge>
                            ))}
                            {thesis.authors.length > MAX_VISIBLE_AUTHORS && (
                              <Badge className="text-xs" variant="outline">
                                +{thesis.authors.length - MAX_VISIBLE_AUTHORS} more
                              </Badge>
                            )}
                          </div>
                        </div>
                      ) : null}

                      {/* Keywords */}
                      {thesis.keywords.length > 0 ? (
                        <div className="space-y-1">
                          <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
                            Keywords
                          </p>
                          <div className="flex flex-wrap gap-1">
                            {thesis.keywords.slice(0, MAX_VISIBLE_KEYWORDS).map(keyword => (
                              <Badge key={keyword.id} className="text-xs" variant="outline">
                                {keyword.name || "Unnamed"}
                              </Badge>
                            ))}
                            {thesis.keywords.length > MAX_VISIBLE_KEYWORDS && (
                              <Badge className="text-xs" variant="outline">
                                +{thesis.keywords.length - MAX_VISIBLE_KEYWORDS}
                              </Badge>
                            )}
                          </div>
                        </div>
                      ) : null}
                    </CardContent>

                    <CardFooter className="flex items-center justify-between pt-0 text-xs text-muted-foreground">
                      <span>
                        Updated{" "}
                        {formatDistanceToNow(new Date(thesis.updated_at ?? new Date()), {
                          addSuffix: true,
                        })}
                      </span>
                      <span>{thesis.references.length || 0} refs</span>
                    </CardFooter>
                  </Card>
                </Link>

                {/* Delete button positioned absolutely outside of Link */}
                <Button
                  className="absolute right-3 top-3 z-10 h-8 w-8 text-destructive opacity-0 transition-opacity hover:bg-destructive/10 hover:text-destructive group-hover:opacity-100"
                  disabled={isDeleteLoading}
                  size="icon"
                  variant="ghost"
                  onClick={async () => await handleDeleteThesis(thesis.id)}
                >
                  <Trash2 className="h-4 w-4" />
                </Button>
              </div>
            ))}
          </div>

          {/* Single AlertDialog for all delete confirmations */}
          <AlertDialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
            <AlertDialogContent>
              <AlertDialogHeader>
                <AlertDialogTitle>Are you sure?</AlertDialogTitle>
                <AlertDialogDescription>
                  This action cannot be undone. This will permanently delete the thesis and all its
                  associated data.
                </AlertDialogDescription>
              </AlertDialogHeader>
              <AlertDialogFooter>
                <AlertDialogCancel onClick={cancelDeleteThesis}>Cancel</AlertDialogCancel>
                <AlertDialogAction
                  className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
                  disabled={isDeleteLoading}
                  onClick={confirmDeleteThesis}
                >
                  {isDeleteLoading ? "Deleting..." : "Delete"}
                </AlertDialogAction>
              </AlertDialogFooter>
            </AlertDialogContent>
          </AlertDialog>
        </>
      ) : (
        /* Empty State */
        <div className="space-y-4 py-12 text-center">
          <div className="mx-auto flex h-24 w-24 items-center justify-center rounded-full bg-muted">
            <FileText className="h-12 w-12 text-muted-foreground" />
          </div>
          <div className="space-y-2">
            <h3 className="text-xl font-semibold">No thesis yet</h3>
            <p className="mx-auto max-w-md text-muted-foreground">
              Start your academic journey by creating your first thesis document. You can add
              content, manage citations, and collaborate with others.
            </p>
          </div>
          <Button className="gap-2" disabled={isCreateLoading} onClick={handleCreateThesis}>
            <Plus className="h-4 w-4" />
            {isCreateLoading ? "Creating..." : "Create Your First Thesis"}
          </Button>
          <ThesisUpload
            trigger={
              <Button className="gap-2" variant="outline">
                <Plus className="h-4 w-4" />
                Upload Existing Thesis
              </Button>
            }
          />
        </div>
      )}
    </div>
  )
}
