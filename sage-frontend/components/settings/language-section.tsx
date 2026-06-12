"use client"

import { useForm } from "react-hook-form"

import { Form, FormControl, FormDescription, FormItem, FormLabel } from "@/components/ui/form"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import type { Language } from "@/types/user-config"
import { isLanguage, LANGUAGE_LABELS, LANGUAGE_OPTIONS } from "@/types/user-config"

export function LanguageSection({
  language,
  setLanguage,
}: {
  language: Language
  setLanguage: (l: Language) => void
}) {
  const form = useForm()

  return (
    <Form {...form}>
      <div className="space-y-4">
        <FormItem>
          <FormLabel>AI Agent Output Language</FormLabel>
          <FormControl>
            <Select
              value={language}
              onValueChange={v => {
                if (isLanguage(v)) {
                  setLanguage(v)
                }
              }}
            >
              <SelectTrigger className="w-full">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {LANGUAGE_OPTIONS.map(key => (
                  <SelectItem key={key} value={key}>
                    {LANGUAGE_LABELS[key as Language]}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </FormControl>
          <FormDescription>Select the language the AI Agent will use for responses</FormDescription>
        </FormItem>
      </div>
    </Form>
  )
}
