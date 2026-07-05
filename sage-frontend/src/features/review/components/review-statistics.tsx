import { AlertCircle, BarChart3, Calculator, Coins, ListChecks, TrendingUp } from "lucide-react"
import { useTranslations } from "next-intl"
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts"

import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Progress } from "@/components/ui/progress"
import type {
  ChartDataItem,
  ReviewProgress,
  ReviewStats,
  ReviewTaskStatus,
  ReviewUsage,
} from "@/types/review"

import type { BarRectangleItem } from "recharts"

const CHART_COLORS = [
  "hsl(var(--chart-1))",
  "hsl(var(--chart-2))",
  "hsl(var(--chart-3))",
  "hsl(var(--chart-4))",
  "hsl(var(--chart-5))",
]

const TOP_RULE_TYPES_COUNT = 3
const TOP_BARS_COUNT = 10
// eslint-disable-next-line no-magic-numbers -- fixed bar corner radii (top-right/bottom-right rounded)
const BAR_RADIUS: [number, number, number, number] = [0, 4, 4, 0]
const DIMMED_OPACITY = 0.3

interface TooltipPayloadItem {
  payload: { name: string; value: number }
  value: number
}

interface CustomTooltipProps {
  active?: boolean
  payload?: TooltipPayloadItem[]
}

const renderTooltipStrong = (chunks: React.ReactNode): React.ReactNode => (
  <span className="font-semibold text-foreground">{chunks}</span>
)

const CustomTooltip = ({ active, payload }: CustomTooltipProps) => {
  const t = useTranslations("review")
  if (active === true && payload != null && payload.length > 0) {
    return (
      <div className="rounded-lg border bg-background p-3 shadow-lg">
        <p className="font-medium">{payload[0].payload.name}</p>
        <p className="text-sm text-muted-foreground">
          {t.rich("chartTooltipCount", {
            value: payload[0].value,
            strong: renderTooltipStrong,
          })}
        </p>
      </div>
    )
  }
  return null
}

// Sub-cent costs need more precision to not render as $0.00.
const COST_DECIMALS = 2
const COST_DECIMALS_PRECISE = 4

const formatCost = (cost: number): string =>
  `$${cost.toFixed(cost >= 1 ? COST_DECIMALS : COST_DECIMALS_PRECISE)}`

const CostCard = ({ usage }: { usage: ReviewUsage | null }) => {
  const t = useTranslations("review")
  return (
    <Card className="transition-transform hover:scale-105 sm:col-span-2">
      <CardHeader className="pb-3">
        <CardDescription className="flex items-center gap-2">
          <Coins className="h-4 w-4" />
          {t("reviewCost")}
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="text-3xl font-bold tabular-nums text-emerald-600 dark:text-emerald-400">
          {usage?.total_cost_usd != null ? formatCost(usage.total_cost_usd) : "—"}
          {usage?.total_cost_usd != null ? (
            <span className="ml-1.5 text-sm font-medium text-muted-foreground">USD</span>
          ) : null}
        </div>
        {usage != null ? (
          <p className="mt-1 text-xs text-muted-foreground">
            {t("costTokens", {
              input: usage.input_tokens.toLocaleString(),
              output: usage.output_tokens.toLocaleString(),
            })}
          </p>
        ) : (
          <p className="mt-1 text-xs text-muted-foreground">{t("costNone")}</p>
        )}
        {usage != null && usage.total_cost_usd == null ? (
          <p className="mt-1 text-xs text-muted-foreground">{t("costUnknown")}</p>
        ) : null}
      </CardContent>
    </Card>
  )
}

const PERCENT_MAX = 100

const ProgressCard = ({
  progress,
  status,
}: {
  progress: ReviewProgress | null
  status: ReviewTaskStatus | null
}) => {
  const t = useTranslations("review")
  const isProcessing = status === "processing"
  const percent =
    progress != null && progress.rules_total > 0
      ? Math.round((progress.rules_completed / progress.rules_total) * PERCENT_MAX)
      : 0

  return (
    <Card className="transition-transform hover:scale-105 sm:col-span-2">
      <CardHeader className="pb-3">
        <CardDescription className="flex items-center gap-2">
          <ListChecks className="h-4 w-4" />
          {t("progressTitle")}
        </CardDescription>
      </CardHeader>
      <CardContent>
        {progress != null ? (
          <>
            <div className="flex items-baseline justify-between">
              <div className="text-3xl font-bold tabular-nums">
                {progress.rules_completed}
                <span className="ml-1 text-sm font-medium text-muted-foreground">
                  / {progress.rules_total}
                </span>
              </div>
              <span className="text-sm font-medium tabular-nums text-muted-foreground">
                {percent}%
              </span>
            </div>
            <Progress className="mt-2 h-2" value={percent} />
            <p className="mt-1 text-xs text-muted-foreground">
              {t("progressRules", {
                completed: progress.rules_completed,
                total: progress.rules_total,
              })}
            </p>
          </>
        ) : (
          <>
            <Progress className={`mt-2 h-2 ${isProcessing ? "animate-pulse" : ""}`} value={0} />
            <p className="mt-1 text-xs text-muted-foreground">
              {isProcessing ? t("progressPreparing") : t("progressUnavailable")}
            </p>
          </>
        )}
      </CardContent>
    </Card>
  )
}

export interface StatisticsCardsProps {
  stats: ReviewStats
  usage?: ReviewUsage | null
  progress?: ReviewProgress | null
  status?: ReviewTaskStatus | null
  onCardClick: (action: string) => void
}

export const StatisticsCards = ({
  stats,
  usage,
  progress,
  status,
  onCardClick,
}: StatisticsCardsProps) => {
  const t = useTranslations("review")
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
      <ProgressCard progress={progress ?? null} status={status ?? null} />
      <Card
        className="cursor-pointer transition-transform hover:scale-105"
        onClick={() => onCardClick("show-all")}
      >
        <CardHeader className="pb-3">
          <CardDescription className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4" />
            {t("totalMistakes")}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="text-3xl font-bold">{stats.totalMistakes}</div>
          <p className="mt-1 text-xs text-muted-foreground">{t("clickToViewAll")}</p>
        </CardContent>
      </Card>

      <Card className="transition-transform hover:scale-105">
        <CardHeader className="pb-3">
          <CardDescription className="flex items-center gap-2">
            <BarChart3 className="h-4 w-4" />
            {t("mistakeTypes")}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="text-3xl font-bold">{stats.uniqueRuleTypes}</div>
        </CardContent>
      </Card>

      <Card
        className="cursor-pointer transition-transform hover:scale-105"
        onClick={() => onCardClick("top-3")}
      >
        <CardHeader className="pb-3">
          <CardDescription className="flex items-center gap-2">
            <TrendingUp className="h-4 w-4" />
            {t("mostCommon")}
          </CardDescription>
        </CardHeader>
        <CardContent>
          {stats.topRuleTypes.length > 0 ? (
            <div className="space-y-1">
              {stats.topRuleTypes.slice(0, TOP_RULE_TYPES_COUNT).map((item) => (
                <div key={`top-${item.name}`} className="flex items-center justify-between text-sm">
                  <span className="truncate">{item.name}</span>
                  <Badge className="ml-2" variant="secondary">
                    {item.count}
                  </Badge>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-3xl font-bold">—</div>
          )}
          <p className="mt-2 text-xs text-muted-foreground">{t("clickToFilterTopThree")}</p>
        </CardContent>
      </Card>

      <Card className="transition-transform hover:scale-105">
        <CardHeader className="pb-3">
          <CardDescription className="flex items-center gap-2">
            <Calculator className="h-4 w-4" />
            {t("avgPerType")}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="text-3xl font-bold">{stats.averagePerType}</div>
        </CardContent>
      </Card>

      <CostCard usage={usage ?? null} />
    </div>
  )
}

const isRecord = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null

// recharts 3 hands click handlers a BarRectangleItem whose datum lives on
// `payload` (typed any) and whose `name` is optional, so guard both.
const getBarName = (barData: BarRectangleItem): string | undefined => {
  const datum: unknown = barData.payload
  if (isRecord(datum) && typeof datum.name === "string") {
    return datum.name
  }
  return typeof barData.name === "string" ? barData.name : undefined
}

export interface InteractiveBarChartProps {
  data: ChartDataItem[]
  selectedTypes: string[]
  onBarClick: (ruleType: string) => void
}

export const InteractiveBarChart = ({
  data,
  selectedTypes,
  onBarClick,
}: InteractiveBarChartProps) => {
  const t = useTranslations("review")
  const topData = data.slice(0, TOP_BARS_COUNT)

  const handleBarClick = (barData: BarRectangleItem) => {
    const name = getBarName(barData)
    if (name !== undefined) {
      onBarClick(name)
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <BarChart3 className="h-5 w-5" />
          {t("topTenDistribution")}
        </CardTitle>
        <CardDescription>{t("chartClickHint")}</CardDescription>
      </CardHeader>
      <CardContent>
        {topData.length === 0 ? (
          <div className="flex h-[200px] items-center justify-center text-sm text-muted-foreground">
            {t("chartEmpty")}
          </div>
        ) : (
          <ResponsiveContainer height={400} width="100%">
            <BarChart data={topData} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis type="number" />
              <YAxis dataKey="name" tick={{ fontSize: 12 }} type="category" width={150} />
              <Tooltip content={<CustomTooltip />} />
              <Bar
                cursor="pointer"
                dataKey="value"
                fill="hsl(var(--primary))"
                radius={BAR_RADIUS}
                onClick={handleBarClick}
              >
                {topData.map((entry, index) => (
                  <Cell
                    key={`cell-${entry.name}`}
                    fill={
                      selectedTypes.length === 0 || selectedTypes.includes(entry.name)
                        ? CHART_COLORS[index % CHART_COLORS.length]
                        : "hsl(var(--muted))"
                    }
                    opacity={
                      selectedTypes.length === 0 || selectedTypes.includes(entry.name)
                        ? 1
                        : DIMMED_OPACITY
                    }
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        )}
      </CardContent>
    </Card>
  )
}
