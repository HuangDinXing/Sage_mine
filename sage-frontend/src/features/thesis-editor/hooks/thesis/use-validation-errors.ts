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
    if (messages.length > 0) {
      const others = useValidationStore.getState().errors.filter((e) => e.type !== type)
      setErrors([...others, ...messages.map((message) => ({ type, message }))])
    }
    // `serialized` tracks the content of `messages`, so it gates re-runs without
    // the array's per-render identity churn; we read `messages` directly to
    // avoid a lossy join/split roundtrip that would mangle multi-line messages.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [type, serialized, setErrors, clearErrors])
}
