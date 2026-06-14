import { useParams } from "next/navigation"

export const useThesisId = () => {
  const params = useParams()
  const thesisId = typeof params.id === "string" ? params.id : ""

  if (thesisId === "") {
    throw new Error("Thesis ID is required but not provided in the URL parameters.")
  }

  return thesisId
}
