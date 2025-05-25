"use client"

import { useState, useEffect, useCallback } from "react"
import { useRouter } from "next/navigation"
import { useToast } from "@/hooks/use-toast"

export function useAuth() {
  const [isAuthenticated, setIsAuthenticated] = useState(false)
  const [user, setUser] = useState<{ email: string } | null>(null)
  const [isLoading, setIsLoading] = useState(true)
  const { toast } = useToast()
  const router = useRouter()

  // 檢查認證狀態
  useEffect(() => {
    const checkAuth = async () => {
      try {
        const response = await fetch("/api/auth/check")
        const data = await response.json()

        setIsAuthenticated(data.isAuthenticated)
        if (data.isAuthenticated && data.user) {
          setUser(data.user)
        }
      } catch (error) {
        console.error("Error checking authentication:", error)
      } finally {
        setIsLoading(false)
      }
    }

    checkAuth()
  }, [])

  const login = useCallback(
    async (email: string, password: string) => {
      setIsLoading(true)
      try {
        const response = await fetch("/api/auth/login", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ email, password }),
        })

        const data = await response.json()

        if (response.ok) {
          setIsAuthenticated(true)
          setUser({ email })
          toast({
            title: "Logged in",
            description: `Welcome back, ${email}!`,
          })
          return true
        } else {
          toast({
            title: "Login failed",
            description: data.message || "Invalid credentials",
            variant: "destructive",
          })
          return false
        }
      } catch (error) {
        console.error("Login error:", error)
        toast({
          title: "Login failed",
          description: "An error occurred during login",
          variant: "destructive",
        })
        return false
      } finally {
        setIsLoading(false)
      }
    },
    [toast]
  )

  const logout = useCallback(async () => {
    setIsLoading(true)
    try {
      await fetch("/api/auth/logout", {
        method: "POST",
      })

      setIsAuthenticated(false)
      setUser(null)
      toast({
        title: "Logged out",
        description: "You have been logged out successfully.",
      })
      router.push("/login")
    } catch (error) {
      console.error("Logout error:", error)
      toast({
        title: "Logout failed",
        description: "An error occurred during logout",
        variant: "destructive",
      })
    } finally {
      setIsLoading(false)
    }
  }, [toast, router])

  return {
    isAuthenticated,
    user,
    login,
    logout,
    isLoading,
  }
}
