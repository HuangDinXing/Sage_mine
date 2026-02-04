import { ChevronDown, ChevronsDown, ChevronsUp, Download, Filter, Search, X } from "lucide-react"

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
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-2">
          <h3 className="text-lg font-semibold">Mistake Details</h3>
          <Badge variant="secondary">
            Showing {filteredCount} / {totalCount}
          </Badge>
        </div>

        <div className="flex flex-wrap gap-2">
          <Button variant="outline" size="sm" onClick={onExport}>
            <Download className="mr-2 h-4 w-4" />
            Export
          </Button>
          <Button variant="outline" size="sm" onClick={onExpandAll}>
            <ChevronsDown className="mr-2 h-4 w-4" />
            Expand All
          </Button>
          <Button variant="outline" size="sm" onClick={onCollapseAll}>
            <ChevronsUp className="mr-2 h-4 w-4" />
            Collapse All
          </Button>
        </div>
      </div>

      <div className="flex flex-wrap gap-4">
        <div className="min-w-[200px] flex-1">
          <Popover>
            <PopoverTrigger asChild>
              <Button variant="outline" className="w-full justify-between">
                <span className="flex items-center gap-2">
                  <Filter className="h-4 w-4" />
                  {selectedTypes.length === 0
                    ? "Filter Mistake Types"
                    : `${selectedTypes.length} types selected`}
                </span>
                <ChevronDown className="h-4 w-4 opacity-50" />
              </Button>
            </PopoverTrigger>
            <PopoverContent className="w-[300px] p-0" align="start">
              <Command>
                <CommandInput placeholder="Search mistake types..." />
                <CommandEmpty>No types found</CommandEmpty>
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
                      <span className="font-semibold">Select All</span>
                    </div>
                  </CommandItem>
                  <Separator className="my-2" />
                  {allRuleTypes.map(type => (
                    <CommandItem
                      key={type}
                      onSelect={() => {
                        if (selectedTypes.includes(type)) {
                          onSelectTypes(selectedTypes.filter(t => t !== type))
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
              placeholder="Search mistakes..."
              value={searchQuery}
              onChange={e => onSearch(e.target.value)}
              className="pl-9"
            />
          </div>
        </div>

        <Select value={sortBy} onValueChange={(value: any) => onSort(value)}>
          <SelectTrigger className="w-[180px]">
            <SelectValue placeholder="Sort by" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="count">Sort by Count</SelectItem>
            <SelectItem value="type">Sort by Type</SelectItem>
            <SelectItem value="location">Sort by Location</SelectItem>
          </SelectContent>
        </Select>

        {(selectedTypes.length > 0 || searchQuery) && (
          <Button variant="ghost" size="sm" onClick={onClearFilters}>
            <X className="mr-2 h-4 w-4" />
            Clear Filters
          </Button>
        )}
      </div>

      {selectedTypes.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {selectedTypes.map(type => (
            <Badge
              key={type}
              variant="secondary"
              className="cursor-pointer hover:bg-secondary/80"
              onClick={() => onSelectTypes(selectedTypes.filter(t => t !== type))}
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
