"use client"

import type { ReactNode } from "react"

import { useAuthGuard } from "@/hooks/auth/use-auth-guard"

interface AuthProviderProps {
  children: ReactNode
}

export const AuthProvider = ({ children }: AuthProviderProps) => {
  useAuthGuard()

  return <>{children}</>
}
