import { useEffect } from "react"

import { usePathname, useRouter } from "next/navigation"

import { useAuthStore } from "@/store/auth-store"

const AUTH_PAGES = ["/login", "/register"]
const PUBLIC_PAGES: string[] = []

export const useAuthGuard = () => {
  const router = useRouter()
  const pathname = usePathname()
  const { isAuthenticated, _hasHydrated } = useAuthStore()

  useEffect(() => {
    // Don't run auth checks until the store has hydrated
    if (!_hasHydrated) return

    const isAuthPage = AUTH_PAGES.includes(pathname)
    const isPublicPage = PUBLIC_PAGES.includes(pathname)

    if (!isAuthenticated && !isAuthPage && !isPublicPage) {
      router.push("/login")
      return
    }

    if (isAuthenticated && isAuthPage) {
      router.push("/")
    }
  }, [isAuthenticated, pathname, router, _hasHydrated])

  return {
    isAuthenticated,
    isAuthPage: AUTH_PAGES.includes(pathname),
  }
}
