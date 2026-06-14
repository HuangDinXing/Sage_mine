// Factory functions for library domain instances
import type { ThesisCreate } from "@/types/thesis"

export const createEmptyThesis = (): ThesisCreate => ({
  title: "Untitled Document",
  content: "",
  abstract: "",
  acknowledgement: "",
  authors: [],
  keywords: [],
  references: [],
})
