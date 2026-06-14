"use client"

import { useEffect } from "react"

import { useValidationStore } from "@/features/thesis-editor/store"

// Replace the caller's validation-store entries (keyed by `type`) without
// touching other types. Keying the effect off a serialized form keeps equal
// re-renders from churning the store.
export const useValidationErrors = (type: string, messages: string[]): void => {
  const { setErrors, clearErrors } = useValidationStore()
  const serialized = messages.join("\n")

  useEffect(() => {
    clearErrors(type)
    if (serialized.length > 0) {
      const others = useValidationStore.getState().errors.filter((e) => e.type !== type)
      setErrors([...others, ...serialized.split("\n").map((message) => ({ type, message }))])
    }
  }, [type, serialized, setErrors, clearErrors])
}
