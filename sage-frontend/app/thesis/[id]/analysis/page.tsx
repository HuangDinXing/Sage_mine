"use client"

import { useParams, useRouter } from "next/navigation"
import { toast } from "sonner"

import {
  CompletedAnalysisState,
  LoadingState,
  NoAnalysisState,
  PendingAnalysisState,
} from "@/components/analysis"
import { AnalysisProvider } from "@/contexts/analysis-context"
import { useAnalysisApi } from "@/hooks/analysis/use-analysis-api"
import { useThesisApi } from "@/hooks/use-thesis-api"
import { handleAnalysisError } from "@/lib/error-handler"
import type { AnalysisActions, AnalysisStatus } from "@/types/analysis"

export default function ThesisAnalysisPage() {
  const params = useParams()
  const router = useRouter()
  const thesisId = String(params.id)

  const { useGetThesis } = useThesisApi()
  const { data: thesis } = useGetThesis(thesisId)

  const {
    useGetAnalysisResult,
    triggerAnalysisMutation,
    deleteAnalysisMutation,
    isTriggeringAnalysis,
    isDeletingAnalysis,
  } = useAnalysisApi()

  const { data: analysisResult, isLoading } = useGetAnalysisResult(thesisId)

  const handleTriggerAnalysis = async () => {
    try {
      await triggerAnalysisMutation.mutateAsync(thesisId)
      toast.success("Analysis started successfully")
    } catch (error) {
      handleAnalysisError(error, "Trigger Analysis")
    }
  }

  const handleDeleteAnalysis = async () => {
    try {
      await deleteAnalysisMutation.mutateAsync(thesisId)
      toast.success("Analysis deleted successfully")
      router.push("/")
    } catch (error) {
      handleAnalysisError(error, "Delete Analysis")
    }
  }

  const handleBack = () => {
    router.push("/")
  }

  const actions: AnalysisActions = {
    onTrigger: handleTriggerAnalysis,
    onDelete: handleDeleteAnalysis,
    onBack: handleBack,
  }

  const status: AnalysisStatus = {
    isTriggering: isTriggeringAnalysis,
    isDeleting: isDeletingAnalysis,
  }

  if (isLoading) {
    return <LoadingState thesis={thesis} />
  }

  return (
    <AnalysisProvider
      thesis={thesis}
      analysisResult={analysisResult}
      isLoading={isLoading}
      actions={actions}
      status={status}
    >
      {analysisResult && analysisResult.status !== "completed" ? (
        <PendingAnalysisState />
      ) : !analysisResult ? (
        <NoAnalysisState />
      ) : (
        <CompletedAnalysisState />
      )}
    </AnalysisProvider>
  )
}
