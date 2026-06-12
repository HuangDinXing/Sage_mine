import { AlertCircle, BarChart3, Calculator, TrendingUp } from "lucide-react"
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
import type { ChartDataItem, AnalysisStats } from "@/types/analysis"

export const CHART_COLORS = [
  "hsl(var(--chart-1))",
  "hsl(var(--chart-2))",
  "hsl(var(--chart-3))",
  "hsl(var(--chart-4))",
  "hsl(var(--chart-5))",
]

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
  const t = useTranslations("analysis")
  if (active && payload && payload.length > 0) {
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

export interface StatisticsCardsProps {
  stats: AnalysisStats
  onCardClick: (action: string) => void
}

export const StatisticsCards = ({ stats, onCardClick }: StatisticsCardsProps) => {
  const t = useTranslations("analysis")
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
      <Card
        className="cursor-pointer transition-all hover:scale-105 hover:shadow-lg"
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

      <Card className="transition-all hover:scale-105 hover:shadow-lg">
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
        className="cursor-pointer transition-all hover:scale-105 hover:shadow-lg"
        onClick={() => onCardClick("top-3")}
      >
        <CardHeader className="pb-3">
          <CardDescription className="flex items-center gap-2">
            <TrendingUp className="h-4 w-4" />
            {t("mostCommon")}
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="space-y-1">
            {stats.topRuleTypes.slice(0, 3).map((item, idx) => (
              <div
                key={`top-${item.name}-${idx}`}
                className="flex items-center justify-between text-sm"
              >
                <span className="truncate">{item.name}</span>
                <Badge variant="secondary" className="ml-2">
                  {item.count}
                </Badge>
              </div>
            ))}
          </div>
          <p className="mt-2 text-xs text-muted-foreground">{t("clickToFilterTopThree")}</p>
        </CardContent>
      </Card>

      <Card className="transition-all hover:scale-105 hover:shadow-lg">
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
    </div>
  )
}

interface BarClickData {
  name: string
  value: number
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
  const t = useTranslations("analysis")
  const topData = data.slice(0, 10)

  const handleBarClick = (barData: BarClickData) => {
    onBarClick(barData.name)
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
        <ResponsiveContainer width="100%" height={400}>
          <BarChart data={topData} layout="vertical">
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis type="number" />
            <YAxis dataKey="name" type="category" width={150} tick={{ fontSize: 12 }} />
            <Tooltip content={<CustomTooltip />} />
            <Bar
              dataKey="value"
              fill="hsl(var(--primary))"
              radius={[0, 4, 4, 0]}
              onClick={handleBarClick}
              cursor="pointer"
            >
              {topData.map((entry, index) => (
                <Cell
                  key={`cell-${entry.name}-${index}`}
                  fill={
                    selectedTypes.length === 0 || selectedTypes.includes(entry.name)
                      ? CHART_COLORS[index % CHART_COLORS.length]
                      : "hsl(var(--muted))"
                  }
                  opacity={
                    selectedTypes.length === 0 || selectedTypes.includes(entry.name) ? 1 : 0.3
                  }
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </CardContent>
    </Card>
  )
}
