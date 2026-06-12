"use client"

import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react"
import type { MutableRefObject } from "react"

import { useRouter } from "next/navigation"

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

const UnsavedChangesContext = createContext<MutableRefObject<boolean> | null>(null)

const findBlockedHref = (target: EventTarget | null): string | null => {
  if (!(target instanceof Element)) {
    return null
  }
  const anchor = target.closest("a[href]")
  if (!(anchor instanceof HTMLAnchorElement) || anchor.target === "_blank") {
    return null
  }
  const href = anchor.getAttribute("href")
  if (href == null || !href.startsWith("/") || href === window.location.pathname) {
    return null
  }
  return href
}

// Intercepts in-app link navigation (and tab close / reload) while a settings
// form has unsaved changes, asking for confirmation before leaving.
export const UnsavedChangesProvider = ({ children }: { children: React.ReactNode }) => {
  const dirtyRef = useRef(false)
  const [pendingHref, setPendingHref] = useState<string | null>(null)
  const router = useRouter()

  useEffect(() => {
    const handleClickCapture = (event: MouseEvent) => {
      if (!dirtyRef.current || event.metaKey || event.ctrlKey || event.shiftKey) {
        return
      }
      const href = findBlockedHref(event.target)
      if (href == null) {
        return
      }
      event.preventDefault()
      event.stopPropagation()
      setPendingHref(href)
    }

    const handleBeforeUnload = (event: BeforeUnloadEvent) => {
      if (dirtyRef.current) {
        event.preventDefault()
      }
    }

    document.addEventListener("click", handleClickCapture, true)
    window.addEventListener("beforeunload", handleBeforeUnload)
    return () => {
      document.removeEventListener("click", handleClickCapture, true)
      window.removeEventListener("beforeunload", handleBeforeUnload)
    }
  }, [])

  const handleLeave = useCallback(() => {
    if (pendingHref != null) {
      dirtyRef.current = false
      router.push(pendingHref)
    }
    setPendingHref(null)
  }, [pendingHref, router])

  const handleStay = useCallback(() => {
    setPendingHref(null)
  }, [])

  return (
    <UnsavedChangesContext.Provider value={dirtyRef}>
      {children}
      <AlertDialog open={pendingHref != null} onOpenChange={open => !open && handleStay()}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>Unsaved changes</AlertDialogTitle>
            <AlertDialogDescription>
              You have unsaved changes on this page. If you leave now, they will be discarded.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel onClick={handleStay}>Stay</AlertDialogCancel>
            <AlertDialogAction onClick={handleLeave}>Discard and leave</AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </UnsavedChangesContext.Provider>
  )
}

// Forms report their dirty state through this hook; writing to a ref avoids
// re-rendering the provider on every keystroke.
export const useUnsavedChangesGuard = (isDirty: boolean) => {
  const dirtyRef = useContext(UnsavedChangesContext)

  useEffect(() => {
    if (dirtyRef == null) {
      return
    }
    dirtyRef.current = isDirty
    return () => {
      dirtyRef.current = false
    }
  }, [dirtyRef, isDirty])
}
