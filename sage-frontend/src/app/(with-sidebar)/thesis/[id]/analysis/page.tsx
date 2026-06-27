"use client"

import { useTranslations } from "next-intl"
import { toast } from "sonner"

import { useParams, useRouter } from "next/navigation"

import {
  ReviewContent,
  ReviewProvider,
  handleReviewError,
  LoadingState,
  useReviewApi,
} from "@/features/review"
import { useThesisApi } from "@/features/thesis-editor"
import type { ReviewActions, ReviewStatus } from "@/types/review"

export default function ThesisReviewPage() {
  const tToasts = useTranslations("toasts")
  const params = useParams()
  const router = useRouter()
  const thesisId = String(params.id)

  const { useGetThesis } = useThesisApi()
  const { data: thesis } = useGetThesis(thesisId)

  const {
    useGetReviewResult,
    triggerReviewMutation,
    stopReviewMutation,
    pauseReviewMutation,
    deleteReviewMutation,
    isTriggeringReview,
    isStoppingReview,
    isPausingReview,
    isDeletingReview,
  } = useReviewApi()

  const { data: analysisResult, isLoading } = useGetReviewResult(thesisId)

  const handleTriggerReview = async () => {
    try {
      await triggerReviewMutation.mutateAsync(thesisId)
      toast.success(tToasts("analysisStarted"))
    } catch (error) {
      handleReviewError(error, "Trigger Review", tToasts("unknownErrorRetry"))
    }
  }

  const handleStopReview = async () => {
    try {
      await stopReviewMutation.mutateAsync(thesisId)
      toast.success(tToasts("analysisStopped"))
    } catch (error) {
      handleReviewError(error, "Stop Review", tToasts("unknownErrorRetry"))
    }
  }

  const handlePauseReview = async () => {
    try {
      await pauseReviewMutation.mutateAsync(thesisId)
      toast.success(tToasts("analysisPaused"))
    } catch (error) {
      handleReviewError(error, "Pause Review", tToasts("unknownErrorRetry"))
    }
  }

  const handleDeleteReview = async () => {
    try {
      await deleteReviewMutation.mutateAsync(thesisId)
      toast.success(tToasts("analysisDeleted"))
      router.push("/")
    } catch (error) {
      handleReviewError(error, "Delete Review", tToasts("unknownErrorRetry"))
    }
  }

  const handleBack = () => {
    router.push("/")
  }

  const actions: ReviewActions = {
    onTrigger: handleTriggerReview,
    onStop: handleStopReview,
    onPause: handlePauseReview,
    onDelete: handleDeleteReview,
    onBack: handleBack,
  }

  const status: ReviewStatus = {
    isTriggering: isTriggeringReview,
    isStopping: isStoppingReview,
    isPausing: isPausingReview,
    isDeleting: isDeletingReview,
  }

  if (isLoading) {
    return <LoadingState thesis={thesis} />
  }

  return (
    <ReviewProvider
      actions={actions}
      analysisResult={analysisResult}
      isLoading={isLoading}
      status={status}
      thesis={thesis}
    >
      <ReviewContent />
    </ReviewProvider>
  )
}
