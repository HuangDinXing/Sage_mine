"use client"

import { useTranslations } from "next-intl"
import { toast } from "sonner"

import { useParams, useRouter } from "next/navigation"

import { AnalysisContent, LoadingState } from "@/components/analysis"
import { AnalysisProvider } from "@/contexts/analysis-context"
import { useAnalysisApi } from "@/hooks/analysis/use-analysis-api"
import { useThesisApi } from "@/hooks/use-thesis-api"
import { handleAnalysisError } from "@/lib/error-handler"
import type { AnalysisActions, AnalysisStatus } from "@/types/analysis"

export default function ThesisAnalysisPage() {
  const tToasts = useTranslations("toasts")
  const params = useParams()
  const router = useRouter()
  const thesisId = String(params.id)

  const { useGetThesis } = useThesisApi()
  const { data: thesis } = useGetThesis(thesisId)

  const {
    useGetAnalysisResult,
    triggerAnalysisMutation,
    stopAnalysisMutation,
    pauseAnalysisMutation,
    deleteAnalysisMutation,
    isTriggeringAnalysis,
    isStoppingAnalysis,
    isPausingAnalysis,
    isDeletingAnalysis,
  } = useAnalysisApi()

  const { data: analysisResult, isLoading } = useGetAnalysisResult(thesisId)

  const handleTriggerAnalysis = async () => {
    try {
      await triggerAnalysisMutation.mutateAsync(thesisId)
      toast.success(tToasts("analysisStarted"))
    } catch (error) {
      handleAnalysisError(error, "Trigger Analysis", tToasts("unknownErrorRetry"))
    }
  }

  const handleStopAnalysis = async () => {
    try {
      await stopAnalysisMutation.mutateAsync(thesisId)
      toast.success(tToasts("analysisStopped"))
    } catch (error) {
      handleAnalysisError(error, "Stop Analysis", tToasts("unknownErrorRetry"))
    }
  }

  const handlePauseAnalysis = async () => {
    try {
      await pauseAnalysisMutation.mutateAsync(thesisId)
      toast.success(tToasts("analysisPaused"))
    } catch (error) {
      handleAnalysisError(error, "Pause Analysis", tToasts("unknownErrorRetry"))
    }
  }

  const handleDeleteAnalysis = async () => {
    try {
      await deleteAnalysisMutation.mutateAsync(thesisId)
      toast.success(tToasts("analysisDeleted"))
      router.push("/")
    } catch (error) {
      handleAnalysisError(error, "Delete Analysis", tToasts("unknownErrorRetry"))
    }
  }

  const handleBack = () => {
    router.push("/")
  }

  const actions: AnalysisActions = {
    onTrigger: handleTriggerAnalysis,
    onStop: handleStopAnalysis,
    onPause: handlePauseAnalysis,
    onDelete: handleDeleteAnalysis,
    onBack: handleBack,
  }

  const status: AnalysisStatus = {
    isTriggering: isTriggeringAnalysis,
    isStopping: isStoppingAnalysis,
    isPausing: isPausingAnalysis,
    isDeleting: isDeletingAnalysis,
  }

  if (isLoading) {
    return <LoadingState thesis={thesis} />
  }

  return (
    <AnalysisProvider
      actions={actions}
      analysisResult={analysisResult}
      isLoading={isLoading}
      status={status}
      thesis={thesis}
    >
      <AnalysisContent />
    </AnalysisProvider>
  )
}
