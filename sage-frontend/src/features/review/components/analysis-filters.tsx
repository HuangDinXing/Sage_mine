import { ChevronDown, ChevronsDown, ChevronsUp, Download, Filter, Search, X } from "lucide-react"
import { useTranslations } from "next-intl"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import {
  Command,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
} from "@/components/ui/command"
import { Input } from "@/components/ui/input"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Separator } from "@/components/ui/separator"

export interface FilterControlsProps {
  allRuleTypes: string[]
  selectedTypes: string[]
  searchQuery: string
  sortBy: "type" | "count" | "location"
  totalCount: number
  filteredCount: number
  onSelectTypes: (types: string[]) => void
  onSearch: (query: string) => void
  onSort: (sort: "type" | "count" | "location") => void
  onClearFilters: () => void
  onExpandAll: () => void
  onCollapseAll: () => void
  onExport: () => void
}

export const FilterControls = ({
  allRuleTypes,
  selectedTypes,
  searchQuery,
  sortBy,
  totalCount,
  filteredCount,
  onSelectTypes,
  onSearch,
  onSort,
  onClearFilters,
  onExpandAll,
  onCollapseAll,
  onExport,
}: FilterControlsProps) => {
  const t = useTranslations("analysis")

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-2">
          <h3 className="text-lg font-semibold">{t("mistakeDetails")}</h3>
          <Badge variant="secondary">
            {t("showingCount", { filtered: filteredCount, total: totalCount })}
          </Badge>
        </div>

        <div className="flex flex-wrap gap-2">
          <Button size="sm" variant="outline" onClick={onExport}>
            <Download className="mr-2 h-4 w-4" />
            {t("export")}
          </Button>
          <Button size="sm" variant="outline" onClick={onExpandAll}>
            <ChevronsDown className="mr-2 h-4 w-4" />
            {t("expandAll")}
          </Button>
          <Button size="sm" variant="outline" onClick={onCollapseAll}>
            <ChevronsUp className="mr-2 h-4 w-4" />
            {t("collapseAll")}
          </Button>
        </div>
      </div>

      <div className="flex flex-wrap gap-4">
        <div className="min-w-[200px] flex-1">
          <Popover>
            <PopoverTrigger asChild>
              <Button className="w-full justify-between" variant="outline">
                <span className="flex items-center gap-2">
                  <Filter className="h-4 w-4" />
                  {selectedTypes.length === 0
                    ? t("filterMistakeTypes")
                    : t("typesSelected", { count: selectedTypes.length })}
                </span>
                <ChevronDown className="h-4 w-4 opacity-50" />
              </Button>
            </PopoverTrigger>
            <PopoverContent align="start" className="w-[300px] p-0">
              <Command>
                <CommandInput placeholder={t("searchMistakeTypesPlaceholder")} />
                <CommandEmpty>{t("noTypesFound")}</CommandEmpty>
                <CommandGroup className="max-h-[300px] overflow-auto">
                  <CommandItem
                    onSelect={() => {
                      if (selectedTypes.length === allRuleTypes.length) {
                        onSelectTypes([])
                      } else {
                        onSelectTypes(allRuleTypes)
                      }
                    }}
                  >
                    <div className="flex items-center gap-2">
                      <Checkbox checked={selectedTypes.length === allRuleTypes.length} />
                      <span className="font-semibold">{t("selectAll")}</span>
                    </div>
                  </CommandItem>
                  <Separator className="my-2" />
                  {allRuleTypes.map((type) => (
                    <CommandItem
                      key={type}
                      onSelect={() => {
                        if (selectedTypes.includes(type)) {
                          onSelectTypes(selectedTypes.filter((selected) => selected !== type))
                        } else {
                          onSelectTypes([...selectedTypes, type])
                        }
                      }}
                    >
                      <div className="flex items-center gap-2">
                        <Checkbox checked={selectedTypes.includes(type)} />
                        <span>{type}</span>
                      </div>
                    </CommandItem>
                  ))}
                </CommandGroup>
              </Command>
            </PopoverContent>
          </Popover>
        </div>

        <div className="min-w-[200px] flex-1">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <Input
              className="pl-9"
              placeholder={t("searchMistakesPlaceholder")}
              value={searchQuery}
              onChange={(e) => onSearch(e.target.value)}
            />
          </div>
        </div>

        <Select
          value={sortBy}
          onValueChange={(value) => {
            if (value === "type" || value === "count" || value === "location") {
              onSort(value)
            }
          }}
        >
          <SelectTrigger className="w-[180px]">
            <SelectValue placeholder={t("sortByPlaceholder")} />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="count">{t("sortByCount")}</SelectItem>
            <SelectItem value="type">{t("sortByType")}</SelectItem>
            <SelectItem value="location">{t("sortByLocation")}</SelectItem>
          </SelectContent>
        </Select>

        {selectedTypes.length > 0 || searchQuery !== "" ? (
          <Button size="sm" variant="ghost" onClick={onClearFilters}>
            <X className="mr-2 h-4 w-4" />
            {t("clearFilters")}
          </Button>
        ) : null}
      </div>

      {selectedTypes.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {selectedTypes.map((type) => (
            <Badge
              key={type}
              className="cursor-pointer hover:bg-secondary/80"
              variant="secondary"
              onClick={() => onSelectTypes(selectedTypes.filter((selected) => selected !== type))}
            >
              {type}
              <X className="ml-1 h-3 w-3" />
            </Badge>
          ))}
        </div>
      )}
    </div>
  )
}
