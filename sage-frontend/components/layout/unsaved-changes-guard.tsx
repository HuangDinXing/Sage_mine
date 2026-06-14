"use client"

import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from "react"

import { useTranslations } from "next-intl"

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

interface UnsavedChangesContextValue {
  setDirty: (isDirty: boolean) => void
  navigate: (href: string) => void
}

const UnsavedChangesContext = createContext<UnsavedChangesContextValue | null>(null)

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
  const t = useTranslations("nav")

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

  const navigate = useCallback(
    (href: string) => {
      if (dirtyRef.current) {
        setPendingHref(href)
      } else {
        router.push(href)
      }
    },
    [router]
  )

  const setDirty = useCallback((isDirty: boolean) => {
    dirtyRef.current = isDirty
  }, [])

  const contextValue = useMemo(() => ({ setDirty, navigate }), [setDirty, navigate])

  return (
    <UnsavedChangesContext.Provider value={contextValue}>
      {children}
      <AlertDialog open={pendingHref != null} onOpenChange={(open) => !open && handleStay()}>
        <AlertDialogContent>
          <AlertDialogHeader>
            <AlertDialogTitle>{t("unsavedChangesTitle")}</AlertDialogTitle>
            <AlertDialogDescription>{t("unsavedChangesDescription")}</AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel onClick={handleStay}>{t("unsavedChangesStay")}</AlertDialogCancel>
            <AlertDialogAction onClick={handleLeave}>{t("unsavedChangesLeave")}</AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </UnsavedChangesContext.Provider>
  )
}

// Forms report their dirty state through this hook; the provider stores it in
// a ref so typing never re-renders the whole layout.
export const useUnsavedChangesGuard = (isDirty: boolean) => {
  const context = useContext(UnsavedChangesContext)
  const setDirty = context?.setDirty

  useEffect(() => {
    if (setDirty == null) {
      return
    }
    setDirty(isDirty)
    return () => {
      setDirty(false)
    }
  }, [setDirty, isDirty])
}

// Programmatic navigation that still respects the unsaved-changes dialog
// (plain router.push would bypass the link-click interception).
export const useGuardedNavigate = () => {
  const context = useContext(UnsavedChangesContext)
  const router = useRouter()

  return context?.navigate ?? ((href: string) => router.push(href))
}
