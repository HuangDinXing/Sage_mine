"use client"

import { create } from "zustand"

export interface ValidationError {
  type: string
  message: string
}

export interface ValidationState {
  errors: ValidationError[]
  hasErrors: boolean
  setErrors: (errors: ValidationError[]) => void
  clearErrors: (type?: string) => void
}

export const useValidationStore = create<ValidationState>()((set, get) => ({
  errors: [],
  hasErrors: false,

  setErrors: (errors) => {
    set({
      errors,
      hasErrors: errors.length > 0,
    })
  },

  clearErrors: (type?: string) => {
    if (type != null && type !== "") {
      const filteredErrors = get().errors.filter((error) => error.type !== type)
      set({
        errors: filteredErrors,
        hasErrors: filteredErrors.length > 0,
      })
    } else {
      set({
        errors: [],
        hasErrors: false,
      })
    }
  },
}))
