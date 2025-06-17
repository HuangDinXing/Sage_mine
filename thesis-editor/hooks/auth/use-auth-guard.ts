import { useEffect } from "react"

import { usePathname, useRouter } from "next/navigation"

import { useAuthStore } from "@/store/auth-store"

const AUTH_PAGES = ["/login", "/register"]

export const useAuthGuard = () => {
  const router = useRouter()
  const pathname = usePathname()
  const { isAuthenticated } = useAuthStore()

  useEffect(() => {
    const isAuthPage = AUTH_PAGES.includes(pathname)

    if (!isAuthenticated && !isAuthPage) {
      router.push("/login")
      return
    }

    if (isAuthenticated && isAuthPage) {
      router.push("/")
    }
  }, [isAuthenticated, pathname, router])

  return {
    isAuthenticated,
    isAuthPage: AUTH_PAGES.includes(pathname),
  }
}
