"use client"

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
import { formatDistanceToNow } from "date-fns"
import { FileText, Plus, Trash2 } from "lucide-react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import { useState } from "react"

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
          {Array.from({ length: 6 }).map((_, i) => (
            <Card key={i} className="animate-pulse">
              <CardHeader>
                <div className="h-6 bg-muted rounded"></div>
                <div className="h-4 bg-muted rounded w-3/4"></div>
              </CardHeader>
              <CardContent>
                <div className="space-y-2">
                  <div className="h-3 bg-muted rounded"></div>
                  <div className="h-3 bg-muted rounded w-5/6"></div>
                  <div className="h-3 bg-muted rounded w-4/6"></div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>
    )
  }

  return (
    <div className="container mx-auto py-8 space-y-6">
      {/* Header */}
      <div className="text-center space-y-4">
        <h1 className="text-4xl font-bold tracking-tight">My Thesis Collection</h1>
        <p className="text-lg text-muted-foreground max-w-2xl mx-auto">
          Manage your academic papers, research documents, and thesis projects all in one place.
        </p>
        <Button onClick={handleCreateThesis} disabled={isCreateLoading} size="lg" className="gap-2">
          <Plus className="h-4 w-4" />
          {isCreateLoading ? "Creating..." : "Create New Thesis"}
        </Button>
      </div>

      {/* Thesis Grid */}
      {thesisList && thesisList.length > 0 ? (
        <>
          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {thesisList.map(thesis => (
              <div key={thesis.id} className="relative group">
                <Link href={`/thesis/${thesis.id}`}>
                  <Card className="h-full transition-all duration-200 hover:shadow-lg hover:scale-[1.02] cursor-pointer">
                    <CardHeader className="pb-3">
                      <div className="flex items-start justify-between">
                        <FileText className="h-8 w-8 text-primary flex-shrink-0" />
                      </div>
                      <CardTitle className="line-clamp-2 text-lg leading-6">
                        {thesis.title || "Untitled Document"}
                      </CardTitle>
                      <CardDescription className="line-clamp-2">
                        {thesis.content
                          ? thesis.content.replace(/[#*`\[\]]/g, "").substring(0, 100) +
                            (thesis.content.length > 100 ? "..." : "")
                          : "No content yet..."}
                      </CardDescription>
                    </CardHeader>

                    <CardContent className="pt-0 space-y-3">
                      {/* Authors */}
                      {thesis.authors && thesis.authors.length > 0 && (
                        <div className="space-y-1">
                          <p className="text-xs font-medium text-muted-foreground uppercase tracking-wide">
                            Authors
                          </p>
                          <div className="flex flex-wrap gap-1">
                            {thesis.authors.slice(0, 2).map(author => (
                              <Badge key={author.id} variant="secondary" className="text-xs">
                                {author.name || "Unnamed Author"}
                              </Badge>
                            ))}
                            {thesis.authors.length > 2 && (
                              <Badge variant="outline" className="text-xs">
                                +{thesis.authors.length - 2} more
                              </Badge>
                            )}
                          </div>
                        </div>
                      )}

                      {/* Keywords */}
                      {thesis.keywords && thesis.keywords.length > 0 && (
                        <div className="space-y-1">
                          <p className="text-xs font-medium text-muted-foreground uppercase tracking-wide">
                            Keywords
                          </p>
                          <div className="flex flex-wrap gap-1">
                            {thesis.keywords.slice(0, 3).map(keyword => (
                              <Badge key={keyword.id} variant="outline" className="text-xs">
                                {keyword.name || "Unnamed"}
                              </Badge>
                            ))}
                            {thesis.keywords.length > 3 && (
                              <Badge variant="outline" className="text-xs">
                                +{thesis.keywords.length - 3}
                              </Badge>
                            )}
                          </div>
                        </div>
                      )}
                    </CardContent>

                    <CardFooter className="pt-0 flex items-center justify-between text-xs text-muted-foreground">
                      <span>
                        Updated{" "}
                        {formatDistanceToNow(new Date(thesis.updated_at || new Date()), {
                          addSuffix: true,
                        })}
                      </span>
                      <span>{thesis.references?.length || 0} refs</span>
                    </CardFooter>
                  </Card>
                </Link>

                {/* Delete button positioned absolutely outside of Link */}
                <Button
                  variant="ghost"
                  size="icon"
                  className="absolute top-3 right-3 opacity-0 group-hover:opacity-100 transition-opacity h-8 w-8 text-destructive hover:text-destructive hover:bg-destructive/10 z-10"
                  onClick={() => handleDeleteThesis(thesis.id)}
                  disabled={isDeleteLoading}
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
                  onClick={confirmDeleteThesis}
                  className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
                  disabled={isDeleteLoading}
                >
                  {isDeleteLoading ? "Deleting..." : "Delete"}
                </AlertDialogAction>
              </AlertDialogFooter>
            </AlertDialogContent>
          </AlertDialog>
        </>
      ) : (
        /* Empty State */
        <div className="text-center py-12 space-y-4">
          <div className="mx-auto w-24 h-24 bg-muted rounded-full flex items-center justify-center">
            <FileText className="h-12 w-12 text-muted-foreground" />
          </div>
          <div className="space-y-2">
            <h3 className="text-xl font-semibold">No thesis yet</h3>
            <p className="text-muted-foreground max-w-md mx-auto">
              Start your academic journey by creating your first thesis document. You can add
              content, manage citations, and collaborate with others.
            </p>
          </div>
          <Button onClick={handleCreateThesis} disabled={isCreateLoading} className="gap-2">
            <Plus className="h-4 w-4" />
            {isCreateLoading ? "Creating..." : "Create Your First Thesis"}
          </Button>
        </div>
      )}
    </div>
  )
}
