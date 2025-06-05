"use client"

import React from "react"

import { useMutation, useQuery } from "@tanstack/react-query"

import { usePathname, useRouter } from "next/navigation"

import { APIError, HTTP_STATUS, sendApiRequest } from "@/lib/api/client"
import type { LoginResponse, User } from "@/types/auth"

const BASE_URL = "/auth"

export function useAuth() {
  const router = useRouter()
  const pathname = usePathname()

  // Query for current user
  const {
    data: user,
    isLoading,
    error: userError,
  } = useQuery({
    queryKey: ["user"],
    queryFn: async () =>
      await sendApiRequest<User>(
        `${BASE_URL}/me`,
        {
          method: "GET",
        },
        false
      ),
    enabled: !["/login", "/register"].includes(pathname),
  })

  // Derived state
  const isAuthenticated = Boolean(user) && userError == null

  const loginMutation = useMutation({
    mutationFn: async (credentials: { email: string; password: string }) =>
      await sendApiRequest<LoginResponse>(`${BASE_URL}/login`, {
        method: "POST",
        data: credentials,
      }),
  })

  const logoutMutation = useMutation({
    mutationFn: async () =>
      await sendApiRequest<null>(`${BASE_URL}/logout`, {
        method: "POST",
      }),
    onSettled: () => {
      router.push("/login")
    },
  })

  const registerMutation = useMutation({
    mutationFn: async (userData: { email: string; password: string; username: string }) =>
      await sendApiRequest<User>(`${BASE_URL}/register`, {
        method: "POST",
        data: userData,
      }),
  })

  // Handle 401 errors by redirecting to login (but not on auth pages)
  React.useEffect(() => {
    if (userError instanceof APIError && userError.status === HTTP_STATUS.UNAUTHORIZED) {
      // Check if we're on an auth-related page
      const authPages = ["/login", "/register"]
      const isAuthPage = authPages.includes(pathname)

      // Only redirect if we're not already on an auth page
      if (!isAuthPage) {
        router.push("/login")
      }
    }
  }, [userError, router, pathname])

  React.useEffect(() => {
    if (isAuthenticated) {
      router.push("/")
    }
  }, [isAuthenticated, router])

  const login = async (email: string, password: string): Promise<boolean> => {
    try {
      await loginMutation.mutateAsync({ email, password })
      return true
    } catch {
      return false
    }
  }

  const logout = async (): Promise<void> => {
    await logoutMutation.mutateAsync()
  }

  const register = async (email: string, password: string, username: string): Promise<boolean> => {
    try {
      await registerMutation.mutateAsync({ email, password, username })
      return true
    } catch {
      return false
    }
  }

  return {
    // Auth state
    isAuthenticated,
    user: user ?? null,
    isLoading:
      isLoading ||
      loginMutation.isPending ||
      logoutMutation.isPending ||
      registerMutation.isPending,

    // Auth methods
    login,
    logout,
    register,

    // Mutation states for granular loading control
    isLoginLoading: loginMutation.isPending,
    isLogoutLoading: logoutMutation.isPending,
    isRegisterLoading: registerMutation.isPending,

    // Error states
    loginError: loginMutation.error,
    logoutError: logoutMutation.error,
    registerError: registerMutation.error,
  }
}
