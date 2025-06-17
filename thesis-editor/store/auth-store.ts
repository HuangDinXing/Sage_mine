import { create } from "zustand"
import { persist } from "zustand/middleware"

import type { User } from "@/types/auth"

interface AuthState {
  token: string | null
  user: User | null
  isAuthenticated: boolean
}

interface AuthActions {
  setAuth: (token: string, user: User) => void
  clearAuth: () => void
  setUser: (user: User) => void
  updateToken: (token: string) => void
}

type AuthStore = AuthState & AuthActions

const createInitialState = (): AuthState => ({
  token: null,
  user: null,
  isAuthenticated: false,
})

export const useAuthStore = create<AuthStore>()(
  persist(
    set => ({
      ...createInitialState(),
      setAuth: (token, user) =>
        set({
          token,
          user,
          isAuthenticated: true,
        }),
      clearAuth: () => set(createInitialState()),
      setUser: user => set({ user }),
      updateToken: token => set({ token }),
    }),
    {
      name: "auth-storage",
      partialize: ({ token, user, isAuthenticated }) => ({
        token,
        user,
        isAuthenticated,
      }),
    }
  )
)
