"use client"

import { useState } from "react"

import { Download } from "lucide-react"
import { Document, Page, pdfjs } from "react-pdf"

import { Button } from "@/components/ui/button"
import {
  Pagination,
  PaginationContent,
  PaginationItem,
  PaginationLink,
  PaginationNext,
  PaginationPrevious,
} from "@/components/ui/pagination"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import type { Thesis } from "@/types"

import "react-pdf/dist/Page/AnnotationLayer.css"
import "react-pdf/dist/Page/TextLayer.css"
pdfjs.GlobalWorkerOptions.workerSrc = new URL(
  "pdfjs-dist/build/pdf.worker.min.mjs",
  import.meta.url
).toString()

interface DocxPreviewProps {
  thesis: Thesis
}

const TEST_PDF_URL = "https://ontheline.trincoll.edu/images/bookdown/sample-local-pdf.pdf"

export const DocxPreview = ({ thesis: _thesis }: DocxPreviewProps) => {
  const [numPages, setNumPages] = useState<number>(0)
  const [pageNumber, setPageNumber] = useState<number>(1)
  const [loading, setLoading] = useState<boolean>(true)
  const onDocumentLoadSuccess = ({ numPages }: { numPages: number }): void => {
    setLoading(false)
    setNumPages(numPages)
  }

  const goToPreviousPage = () => {
    if (pageNumber <= 1) return
    setPageNumber(pageNumber - 1)
  }

  const goToNextPage = () => {
    if (pageNumber >= numPages) return
    setPageNumber(pageNumber + 1)
  }

  const goToPage = (page: number) => {
    if (page < 1 || page > numPages) return
    setPageNumber(page)
  }

  return (
    <div className="relative flex h-full select-none flex-col">
      <div className="flex-1 overflow-auto">
        <div className="flex justify-center p-4">
          <Document
            file={TEST_PDF_URL}
            loading={<LoadingPdf />}
            onLoadSuccess={onDocumentLoadSuccess}
          >
            <Page pageNumber={pageNumber} width={undefined} />
          </Document>
        </div>
      </div>

      {!loading && (
        <>
          <div className="group absolute bottom-4 left-1/2 z-10 -translate-x-1/2">
            <div className="opacity-0 transition-opacity duration-300 group-hover:opacity-100">
              <PaginationControls
                currentPage={pageNumber}
                totalPages={numPages}
                onNext={goToNextPage}
                onPageChange={goToPage}
                onPrevious={goToPreviousPage}
              />
            </div>
          </div>

          <div className="absolute right-8 top-4 z-10">
            <DocxActions />
          </div>
        </>
      )}
    </div>
  )
}

const LoadingPdf = () => (
  <div className="flex min-h-[600px] flex-col items-center justify-center space-y-4 p-8">
    <div className="flex flex-col items-center space-y-4">
      <div className="h-8 w-8 animate-spin rounded-full border-2 border-primary border-t-transparent" />
      <div className="text-center">
        <p className="text-sm text-muted-foreground">載入 PDF 中...</p>
      </div>
    </div>
  </div>
)

const DocxActions = () => (
  <div className="flex items-center gap-2">
    <Tooltip>
      <TooltipTrigger asChild>
        <Button size="icon" variant="outline">
          <Download className="h-4 w-4" />
        </Button>
      </TooltipTrigger>
      <TooltipContent>
        <p>Download</p>
      </TooltipContent>
    </Tooltip>
  </div>
)

interface PaginationControlsProps {
  currentPage: number
  totalPages: number
  onNext: () => void
  onPageChange: (page: number) => void
  onPrevious: () => void
}

const PaginationControls = ({
  currentPage,
  totalPages,
  onNext,
  onPageChange,
  onPrevious,
}: PaginationControlsProps) => {
  const ELLIPSIS = "..." as const
  const MAX_VISIBLE_PAGES = 5
  const EDGE_THRESHOLD = 3
  const EDGE_DISPLAY_COUNT = 4
  const CONTEXT_RANGE = 1

  const generatePageNumbers = () => {
    const pages: (number | string)[] = []

    if (totalPages <= MAX_VISIBLE_PAGES) {
      for (let i = 1; i <= totalPages; i++) {
        pages.push(i)
      }
      return pages
    }

    if (currentPage <= EDGE_THRESHOLD) {
      for (let i = 1; i <= EDGE_DISPLAY_COUNT; i++) {
        pages.push(i)
      }
      pages.push(ELLIPSIS)
      pages.push(totalPages)
      return pages
    }

    if (currentPage >= totalPages - (EDGE_THRESHOLD - 1)) {
      pages.push(1)
      pages.push(ELLIPSIS)
      for (let i = totalPages - EDGE_THRESHOLD; i <= totalPages; i++) {
        pages.push(i)
      }
      return pages
    }

    pages.push(1)
    pages.push(ELLIPSIS)
    for (let i = currentPage - CONTEXT_RANGE; i <= currentPage + CONTEXT_RANGE; i++) {
      pages.push(i)
    }
    pages.push(ELLIPSIS)
    pages.push(totalPages)

    return pages
  }

  const handlePageClick = (page: number | string) => {
    if (typeof page === "number") {
      onPageChange(page)
    }
  }

  return (
    <div className="rounded-lg border bg-white/90 p-1 shadow-lg backdrop-blur-sm">
      <Pagination>
        <PaginationContent className="gap-1">
          <PaginationItem>
            <PaginationPrevious
              className={`h-8 px-2 text-xs ${currentPage <= 1 ? "pointer-events-none opacity-50" : "cursor-pointer"}`}
              onClick={onPrevious}
            />
          </PaginationItem>

          {generatePageNumbers().map(page => (
            <PaginationItem key={`pagination-${page}`}>
              {page === ELLIPSIS ? (
                <span className="flex h-8 w-8 items-center justify-center text-xs">...</span>
              ) : (
                <PaginationLink
                  className="h-8 w-8 cursor-pointer text-xs"
                  isActive={page === currentPage}
                  onClick={() => handlePageClick(page)}
                >
                  {page}
                </PaginationLink>
              )}
            </PaginationItem>
          ))}

          <PaginationItem>
            <PaginationNext
              className={`h-8 px-2 text-xs ${
                currentPage >= totalPages ? "pointer-events-none opacity-50" : "cursor-pointer"
              }`}
              onClick={onNext}
            />
          </PaginationItem>
        </PaginationContent>
      </Pagination>
    </div>
  )
}
