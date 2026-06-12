"use client"

import { ArrowUpDown, Plus, Search, Upload, X } from "lucide-react"
import { useTranslations } from "next-intl"

import { Button } from "@/components/ui/button"
import {
  InputGroup,
  InputGroupAddon,
  InputGroupButton,
  InputGroupInput,
} from "@/components/ui/input-group"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { useThesisFilters } from "@/hooks/use-thesis-filters"
import {
  THESIS_SORT_OPTIONS,
  THESIS_STATUS_FILTERS
  
  
} from "@/lib/thesis-filters"
import type {ThesisSortOption, ThesisStatusFilter} from "@/lib/thesis-filters";

import { ThesisUpload } from "./thesis-upload"

export interface ThesisToolbarProps {
  isCreateLoading?: boolean
  onCreate?: () => void
}

const STATUS_LABEL_KEYS: Record<ThesisStatusFilter, string> = {
  all: "statusFilterAll",
  notAnalyzed: "statusFilterNotAnalyzed",
  inProgress: "statusFilterInProgress",
  completed: "statusFilterCompleted",
  failed: "statusFilterFailed",
}

const SORT_LABEL_KEYS: Record<ThesisSortOption, string> = {
  updated: "sortUpdated",
  created: "sortCreated",
  title: "sortTitle",
}

export default function ThesisToolbar({ isCreateLoading = false, onCreate }: ThesisToolbarProps) {
  const t = useTranslations("home")
  const { filters, setFilters } = useThesisFilters()

  const uploadTrigger = (
    <Button className="gap-2" variant="outline">
      <Upload className="h-4 w-4" />
      {t("upload")}
    </Button>
  )

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-2 sm:flex-row sm:items-center">
        <InputGroup className="h-10 sm:max-w-xs">
          <InputGroupInput
            placeholder={t("searchPlaceholder")}
            value={filters.q}
            onChange={async e => await setFilters({ q: e.target.value })}
          />
          <InputGroupAddon>
            <Search />
          </InputGroupAddon>
          {filters.q !== "" && (
            <InputGroupAddon align="inline-end">
              <InputGroupButton
                aria-label={t("clearSearchAria")}
                size="icon-xs"
                onClick={async () => await setFilters({ q: "" })}
              >
                <X />
              </InputGroupButton>
            </InputGroupAddon>
          )}
        </InputGroup>

        <Select
          value={filters.sort}
          onValueChange={async value => await setFilters({ sort: value as ThesisSortOption })}
        >
          <SelectTrigger aria-label={t("sortAria")} className="w-full gap-2 sm:w-44">
            <ArrowUpDown className="h-4 w-4 shrink-0 text-muted-foreground" />
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {THESIS_SORT_OPTIONS.map(option => (
              <SelectItem key={option} value={option}>
                {t(SORT_LABEL_KEYS[option])}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        <div className="flex gap-2 sm:ml-auto">
          <ThesisUpload trigger={uploadTrigger} />
          <Button className="gap-2" disabled={isCreateLoading} onClick={onCreate}>
            <Plus className="h-4 w-4" />
            {isCreateLoading ? t("creating") : t("newThesis")}
          </Button>
        </div>
      </div>

      <ToggleGroup
        className="flex-wrap justify-start gap-2"
        size="sm"
        type="single"
        value={filters.status}
        variant="outline"
        onValueChange={async value =>
          await setFilters({ status: (value || "all") as ThesisStatusFilter })
        }
      >
        {THESIS_STATUS_FILTERS.map(status => (
          <ToggleGroupItem key={status} className="rounded-full px-3" value={status}>
            {t(STATUS_LABEL_KEYS[status])}
          </ToggleGroupItem>
        ))}
      </ToggleGroup>
    </div>
  )
}
