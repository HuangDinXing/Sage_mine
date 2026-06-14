"use client"

import type { ReactNode } from "react"

import { useAuthGuard } from "@/features/auth"

interface AuthProviderProps {
  children: ReactNode
}

export function AuthProvider({ children }: AuthProviderProps) {
  useAuthGuard()

  return <>{children}</>
}
