"use client"

import { useEffect } from "react"

import { useMutation, useQuery } from "@tanstack/react-query"

import { usePathname, useRouter } from "next/navigation"

import { APIError, HTTP_STATUS, sendApiRequest } from "@/lib/api/client"
import { useAuthStore } from "@/store/auth-store"
import type { LoginResponse, User } from "@/types/auth"

import { queryClient } from "../../lib/react-query/client"

const AUTH_ROUTES = ["/login", "/register"] as const
const BASE_URL = "/auth"

interface LoginCredentials {
  email: string
  password: string
}

interface RegisterData extends LoginCredentials {
  username: string
}

export function useAuth() {
  const router = useRouter()
  const pathname = usePathname()
  const { user, isAuthenticated, setAuth, clearAuth, setUser } = useAuthStore()

  const isOnAuthPage = AUTH_ROUTES.some((route) => route === pathname)

  const { isLoading, error: userError } = useQuery({
    queryKey: ["user"],
    queryFn: async () => {
      const userData = await sendApiRequest<User>(`${BASE_URL}/me`, { method: "GET" }, false)
      setUser(userData)
      return userData
    },
    enabled: !isOnAuthPage && isAuthenticated,
  })

  const loginMutation = useMutation({
    mutationFn: async (credentials: LoginCredentials) =>
      await sendApiRequest<LoginResponse>(`${BASE_URL}/login`, {
        method: "POST",
        data: credentials,
      }),
    onSuccess: ({ access_token, user: userData }) => {
      setAuth(access_token, userData)
      queryClient.invalidateQueries({ queryKey: ["thesis"] })
    },
  })

  const logoutMutation = useMutation({
    mutationFn: async () => await sendApiRequest<null>(`${BASE_URL}/logout`, { method: "POST" }),
    onSettled: () => {
      clearAuth()
      router.push("/login")
      queryClient.invalidateQueries({ queryKey: ["thesis"] })
    },
  })

  const registerMutation = useMutation({
    mutationFn: async (userData: RegisterData) =>
      await sendApiRequest<User>(`${BASE_URL}/register`, {
        method: "POST",
        data: userData,
      }),
    onSuccess: () => {
      router.push("/login")
    },
  })

  const handleUnauthorizedError = () => {
    if (!(userError instanceof APIError) || userError.status !== HTTP_STATUS.UNAUTHORIZED) {
      return
    }

    if (isOnAuthPage) {
      return
    }

    clearAuth()
    router.push("/login")
  }

  const handleAuthenticatedRedirect = () => {
    if (!isAuthenticated || isLoading || !isOnAuthPage) {
      return
    }

    router.push("/")
  }

  useEffect(handleUnauthorizedError, [userError, router, pathname, clearAuth, isOnAuthPage])
  useEffect(handleAuthenticatedRedirect, [isAuthenticated, isLoading, router, isOnAuthPage])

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

  const isAnyLoading =
    isLoading || loginMutation.isPending || logoutMutation.isPending || registerMutation.isPending

  return {
    // State
    isAuthenticated,
    user,
    isLoading: isAnyLoading,

    // Actions
    login,
    logout,
    register,

    // Individual loading states
    isLoginLoading: loginMutation.isPending,
    isLogoutLoading: logoutMutation.isPending,
    isRegisterLoading: registerMutation.isPending,

    // Errors
    loginError: loginMutation.error,
    logoutError: logoutMutation.error,
    registerError: registerMutation.error,
  }
}
