import { create } from "zustand"
import { persist } from "zustand/middleware"

import type { User } from "@/types/auth"

interface AuthState {
  token: string | null
  user: User | null
  isAuthenticated: boolean
  _hasHydrated: boolean
}

interface AuthActions {
  setAuth: (token: string, user: User) => void
  clearAuth: () => void
  setUser: (user: User) => void
  updateToken: (token: string) => void
  setHasHydrated: (state: boolean) => void
}

type AuthStore = AuthState & AuthActions

const createInitialState = (): AuthState => ({
  token: null,
  user: null,
  isAuthenticated: false,
  _hasHydrated: false,
})

export const useAuthStore = create<AuthStore>()(
  persist(
    (set) => ({
      ...createInitialState(),
      setAuth: (token, user) =>
        set({
          token,
          user,
          isAuthenticated: true,
        }),
      clearAuth: () => set(createInitialState()),
      setUser: (user) => set({ user }),
      updateToken: (token) => set({ token }),
      setHasHydrated: (state: boolean) => set({ _hasHydrated: state }),
    }),
    {
      name: "auth-storage",
      partialize: ({ token, user, isAuthenticated }) => ({
        token,
        user,
        isAuthenticated,
      }),
      onRehydrateStorage: () => (state) => {
        state?.setHasHydrated(true)
      },
    }
  )
)
