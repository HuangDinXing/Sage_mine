"use client"

import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  CheckCircle2,
  Clock,
  FileSearch,
  FileText,
  Info,
  Loader2,
  RefreshCw,
  Trash2,
} from "lucide-react"

import { useParams, useRouter } from "next/navigation"

import { Markdown } from "@/components/thesis-editor/shared/markdown"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Separator } from "@/components/ui/separator"
import { useAnalysisApi } from "@/hooks/analysis/use-analysis-api"
import { useThesisApi } from "@/hooks/use-thesis-api"
import type { AnalysisTaskResult, AnalysisTaskStatus } from "@/types/analysis"
import type { Thesis } from "@/types/models"

const FALLBACK_TITLE = "Loading..."

type StatusInfo = {
  icon: typeof Clock
  color: string
  bg: string
  label: string
}

const STATUS_CONFIG: Record<string, StatusInfo> = {
  pending: {
    icon: Clock,
    color: "text-blue-500",
    bg: "bg-blue-500/10",
    label: "Queued",
  },
  processing: {
    icon: Loader2,
    color: "text-blue-500",
    bg: "bg-blue-500/10",
    label: "Analyzing",
  },
  completed: {
    icon: CheckCircle2,
    color: "text-green-500",
    bg: "bg-green-500/10",
    label: "Completed",
  },
  failed: {
    icon: AlertCircle,
    color: "text-red-500",
    bg: "bg-red-500/10",
    label: "Failed",
  },
}

const getStatusInfo = (status?: string): StatusInfo => {
  if (status && status in STATUS_CONFIG) {
    return STATUS_CONFIG[status as keyof typeof STATUS_CONFIG]
  }

  return {
    icon: Info,
    color: "text-gray-500",
    bg: "bg-gray-500/10",
    label: "Unknown",
  }
}

const BackButton = () => {
  const router = useRouter()

  return (
    <Button
      className="fixed bottom-4 right-4 z-50 gap-2 sm:bottom-6 sm:right-6"
      variant="ghost"
      onClick={() => router.push("/")}
    >
      <ArrowLeft className="h-4 w-4" />
      Back to Thesis List
    </Button>
  )
}

const HeaderActions = ({
  status,
  isTriggering,
  isDeleting,
  onTrigger,
  onDelete,
}: {
  status?: AnalysisTaskStatus | null
  isTriggering: boolean
  isDeleting: boolean
  onTrigger: () => void
  onDelete: () => void
}) => {
  const allDisabled = status === "processing"
  const triggerDisabled = allDisabled || status === "pending" || isTriggering
  const deleteDisabled = allDisabled || isDeleting

  return (
    <div className="flex w-full flex-col items-stretch gap-2 sm:w-auto sm:flex-row sm:items-center">
      <Button
        className="h-8 w-full gap-2 sm:w-auto"
        disabled={triggerDisabled}
        size="sm"
        variant="outline"
        onClick={onTrigger}
      >
        {isTriggering ? (
          <>
            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            Triggering...
          </>
        ) : (
          <>
            <RefreshCw className="mr-2 h-4 w-4" />
            {status ? "Re-analyze" : "Start Analysis"}
          </>
        )}
      </Button>

      <Button
        className="w-full sm:w-auto"
        disabled={deleteDisabled}
        size="sm"
        variant="destructive"
        onClick={onDelete}
      >
        {isDeleting ? (
          <>
            <Loader2 className="mr-2 h-4 w-4 animate-spin" />
            Deleting...
          </>
        ) : (
          <>
            <Trash2 className="mr-2 h-4 w-4" />
            Delete
          </>
        )}
      </Button>
    </div>
  )
}

const LoadingState = () => (
  <div className="container mx-auto max-w-4xl space-y-6 px-4 py-8 sm:px-6">
    <BackButton />
    <div className="flex min-h-[240px] items-center justify-center sm:min-h-[400px]">
      <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
    </div>
  </div>
)

const PendingAnalysisState = ({
  analysisResult,
  isDeletingAnalysis,
  isTriggeringAnalysis,
  onDelete,
  onTrigger,
  thesis,
}: {
  analysisResult: AnalysisTaskResult
  isDeletingAnalysis: boolean
  isTriggeringAnalysis: boolean
  onDelete: () => void
  onTrigger: () => void
  thesis: Thesis | null | undefined
}) => {
  const statusInfo = getStatusInfo(analysisResult.status)
  const StatusIcon = statusInfo.icon
  const isPending = analysisResult.status === "pending"
  const isProcessing = analysisResult.status === "processing"
  const isFailed = analysisResult.status === "failed"

  return (
    <div className="container mx-auto max-w-4xl space-y-6 px-4 py-8 sm:px-6">
      <BackButton />

      <Card className="border-2">
        <CardHeader className="space-y-4">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
            <div className="space-y-1">
              <CardTitle className="flex items-center gap-2 text-2xl">
                <FileSearch className="h-6 w-6" />
                Thesis Error Analysis
              </CardTitle>
              <CardDescription className="break-words text-base">
                {thesis?.title ?? FALLBACK_TITLE}
              </CardDescription>
            </div>
            <div className="flex items-center gap-4">
              <Badge className={`gap-2 ${statusInfo.bg} ${statusInfo.color}`} variant="outline">
                {isProcessing ? (
                  <StatusIcon className="h-4 w-4 animate-spin" />
                ) : (
                  <StatusIcon className="h-4 w-4" />
                )}
                {statusInfo.label}
              </Badge>

              <HeaderActions
                isDeleting={isDeletingAnalysis}
                isTriggering={isTriggeringAnalysis}
                status={analysisResult.status}
                onDelete={onDelete}
                onTrigger={onTrigger}
              />
            </div>
          </div>
          <Separator />
        </CardHeader>
        <CardContent className="space-y-6">
          {isPending ? (
            <Alert className="border-blue-500/50">
              <Clock className="h-5 w-5 text-blue-500" />
              <AlertTitle className="text-lg">Queued</AlertTitle>
              <AlertDescription className="mt-2 text-base">
                Your analysis task has been scheduled. The system will automatically start the error
                detection process. Please check back later for results.
              </AlertDescription>
            </Alert>
          ) : null}

          {isProcessing ? (
            <Alert className="border-blue-500/50">
              <Loader2 className="h-5 w-5 animate-spin text-blue-500" />
              <AlertTitle className="text-lg">Analysis in Progress</AlertTitle>
              <AlertDescription className="mt-2 text-base">
                The system is performing a comprehensive error detection analysis of your thesis,
                including syntax, formatting, citations, and more. This may take a few minutes.
              </AlertDescription>
            </Alert>
          ) : null}

          {isFailed ? (
            <Alert className="border-red-500/50" variant="destructive">
              <AlertCircle className="h-5 w-5" />
              <AlertTitle className="text-lg">Analysis Failed</AlertTitle>
              <AlertDescription className="mt-2 text-base">
                {analysisResult.error_message ??
                  "An error occurred during analysis. This may be due to file format issues or temporary system issues. Please try again."}
              </AlertDescription>
            </Alert>
          ) : null}

          {/* Actions moved to CardHeader (HeaderActions) */}

          <div className="rounded-lg border bg-muted/30 p-4 text-sm text-muted-foreground">
            <div className="flex items-start gap-2">
              <Info className="mt-0.5 h-4 w-4 flex-shrink-0" />
              <p>
                Once analysis is complete, you can view a detailed error report here, including
                specific error locations, types, and recommended corrections.
              </p>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  )
}

const NoAnalysisState = ({
  isTriggeringAnalysis,
  isDeletingAnalysis,
  onTrigger,
  onDelete,
  thesis,
}: {
  isTriggeringAnalysis: boolean
  isDeletingAnalysis: boolean
  onTrigger: () => void
  onDelete: () => void
  thesis: Thesis | null | undefined
}) => (
  <div className="container mx-auto max-w-4xl space-y-6 px-4 py-8 sm:px-6">
    <BackButton />

    <Card className="border-2">
      <CardHeader>
        <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <CardTitle className="flex items-center gap-2 text-2xl">
              <FileSearch className="h-6 w-6" />
              Thesis Error Analysis
            </CardTitle>
            <CardDescription className="break-words text-base">
              {thesis?.title ?? FALLBACK_TITLE}
            </CardDescription>
          </div>
          <HeaderActions
            isDeleting={isDeletingAnalysis}
            isTriggering={isTriggeringAnalysis}
            status={null}
            onDelete={onDelete}
            onTrigger={onTrigger}
          />
        </div>
      </CardHeader>
      <CardContent className="space-y-6">
        <div className="flex min-h-[220px] flex-col items-center justify-center gap-4 rounded-lg border-2 border-dashed text-center sm:min-h-[300px]">
          <div className="rounded-full bg-muted p-6">
            <AlertTriangle className="h-12 w-12 text-muted-foreground" />
          </div>
          <div className="space-y-2">
            <h3 className="text-xl font-semibold">No Analysis Yet</h3>
            <p className="max-w-md text-muted-foreground">
              The system will perform a comprehensive error detection analysis of your thesis,
              including syntax errors, formatting issues, citation compliance, and structural
              integrity.
            </p>
          </div>
        </div>

        {/* Action controls moved to header (HeaderActions) */}

        <div className="space-y-3 rounded-lg border bg-muted/30 p-4 text-sm">
          <div className="flex items-center gap-2 font-medium">
            <Info className="h-4 w-4" />
            Analysis includes:
          </div>
          <ul className="ml-6 space-y-1 text-muted-foreground">
            <li>• Grammar and syntax error detection</li>
            <li>• Format and layout compliance check</li>
            <li>• Citation format validation</li>
            <li>• Structure integrity analysis</li>
          </ul>
        </div>
      </CardContent>
    </Card>
  </div>
)

const CompletedAnalysisState = ({
  analysisResult,
  thesis,
  isTriggeringAnalysis,
  isDeletingAnalysis,
  onTrigger,
  onDelete,
}: {
  analysisResult: AnalysisTaskResult
  thesis: Thesis | null | undefined
  isTriggeringAnalysis: boolean
  isDeletingAnalysis: boolean
  onTrigger: () => void
  onDelete: () => void
}) => (
  <div className="container mx-auto max-w-4xl space-y-6 px-4 py-8 sm:px-6">
    <BackButton />

    {analysisResult.result ? (
      <Card className="min-h-[60vh] border-2 md:min-h-screen">
        <CardHeader className="space-y-4 pb-4">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex items-center gap-3">
              <div className="rounded-lg bg-primary/10 p-2.5">
                <FileText className="h-6 w-6 text-primary" />
              </div>
              <div className="min-w-0 flex-1">
                <h1 className="text-2xl font-bold leading-tight">Thesis Error Analysis Report</h1>
                <p className="mt-1 break-words text-sm text-muted-foreground">
                  {thesis?.title ?? FALLBACK_TITLE}
                </p>
              </div>
            </div>

            <HeaderActions
              isDeleting={isDeletingAnalysis}
              isTriggering={isTriggeringAnalysis}
              status={analysisResult.status}
              onDelete={onDelete}
              onTrigger={onTrigger}
            />
          </div>
          <Separator />
        </CardHeader>
        <CardContent className="p-0">
          <div className="prose prose-sm max-w-none p-4 dark:prose-invert sm:p-6">
            <Markdown content={analysisResult.result} debounce={0} />
          </div>
        </CardContent>
      </Card>
    ) : (
      <Card>
        <CardContent className="flex min-h-[300px] items-center justify-center p-6">
          <div className="text-center text-muted-foreground">
            <AlertCircle className="mx-auto mb-3 h-12 w-12" />
            <p>Unable to load analysis results</p>
          </div>
        </CardContent>
      </Card>
    )}
  </div>
)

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
    } catch (error) {
      console.error(error)
    }
  }

  const handleDeleteAnalysis = async () => {
    try {
      await deleteAnalysisMutation.mutateAsync(thesisId)
      router.push("/")
    } catch (error) {
      console.error(error)
    }
  }

  if (isLoading) {
    return <LoadingState />
  }

  if (analysisResult && analysisResult.status !== "completed") {
    return (
      <PendingAnalysisState
        analysisResult={analysisResult}
        isDeletingAnalysis={isDeletingAnalysis}
        isTriggeringAnalysis={isTriggeringAnalysis}
        thesis={thesis}
        onDelete={handleDeleteAnalysis}
        onTrigger={handleTriggerAnalysis}
      />
    )
  }

  if (!analysisResult) {
    return (
      <NoAnalysisState
        isDeletingAnalysis={isDeletingAnalysis}
        isTriggeringAnalysis={isTriggeringAnalysis}
        thesis={thesis}
        onDelete={handleDeleteAnalysis}
        onTrigger={handleTriggerAnalysis}
      />
    )
  }

  return (
    <CompletedAnalysisState
      analysisResult={analysisResult}
      isDeletingAnalysis={isDeletingAnalysis}
      isTriggeringAnalysis={isTriggeringAnalysis}
      thesis={thesis}
      onDelete={handleDeleteAnalysis}
      onTrigger={handleTriggerAnalysis}
    />
  )
}
