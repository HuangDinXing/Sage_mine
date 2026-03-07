"use client"

import { zodResolver } from "@hookform/resolvers/zod"
import { useForm } from "react-hook-form"
import { z } from "zod"

import { useThesisDataContext } from "@/components/thesis-editor/providers"
import { Button } from "@/components/ui/button"
import {
  Form,
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { useThesisApi } from "@/hooks/use-thesis-api"
import { useToast } from "@/hooks/use-toast"
import type { ThesisSettingsUpdate } from "@/types/models"

const thesisSettingsSchema = z.object({
  template_name: z.enum(["thesis", "conference"], {
    required_error: "Please select a template",
  }),
  csl_style: z.enum(["ieee", "nature", "apa-numeric"], {
    required_error: "Please select a citation style",
  }),
  language: z.enum(["en", "zh-TW"], {
    required_error: "Please select a language",
  }),
})

type ThesisSettingsFormData = z.infer<typeof thesisSettingsSchema>

const DEFAULT_SETTINGS: ThesisSettingsFormData = {
  template_name: "thesis",
  csl_style: "ieee",
  language: "zh-TW",
}

export function SettingsMode() {
  const { thesis } = useThesisDataContext()
  const { updateThesisSettings } = useThesisApi()
  const { toast } = useToast()

  const isValidTemplate = (value: string): value is "thesis" | "conference" =>
    ["thesis", "conference"].includes(value)

  const isValidCslStyle = (value: string): value is "ieee" | "nature" | "apa-numeric" =>
    ["ieee", "nature", "apa-numeric"].includes(value)

  const isValidLanguage = (value: string): value is "en" | "zh-TW" =>
    ["en", "zh-TW"].includes(value)

  const form = useForm<ThesisSettingsFormData>({
    resolver: zodResolver(thesisSettingsSchema),
    defaultValues: thesis?.thesis_settings
      ? {
          template_name: isValidTemplate(thesis.thesis_settings.template_name)
            ? thesis.thesis_settings.template_name
            : DEFAULT_SETTINGS.template_name,
          csl_style: isValidCslStyle(thesis.thesis_settings.csl_style)
            ? thesis.thesis_settings.csl_style
            : DEFAULT_SETTINGS.csl_style,
          language: isValidLanguage(thesis.thesis_settings.language)
            ? thesis.thesis_settings.language
            : DEFAULT_SETTINGS.language,
        }
      : DEFAULT_SETTINGS,
  })

  const onSubmit = async (data: ThesisSettingsFormData) => {
    if (!thesis) return

    const success = await updateThesisSettings(thesis.id, data as ThesisSettingsUpdate)

    if (success) {
      toast({
        title: "Settings Updated",
        description: "Thesis settings have been successfully saved",
      })
    } else {
      toast({
        title: "Update Failed",
        description: "Unable to update settings, please try again later",
        variant: "destructive",
      })
    }
  }

  if (!thesis) {
    return (
      <div className="h-full flex-1 overflow-auto p-4">
        <div className="mx-auto max-w-3xl py-12 text-center">
          <p className="text-muted-foreground">No thesis loaded</p>
        </div>
      </div>
    )
  }

  return (
    <div className="h-full flex-1 overflow-auto p-4">
      <div className="mx-auto max-w-3xl">
        <Form {...form}>
          <form className="space-y-6" onSubmit={form.handleSubmit(onSubmit)}>
            <FormField
              control={form.control}
              name="template_name"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Template Name</FormLabel>
                  <Select defaultValue={field.value} onValueChange={field.onChange}>
                    <FormControl>
                      <SelectTrigger>
                        <SelectValue placeholder="Select template" />
                      </SelectTrigger>
                    </FormControl>
                    <SelectContent>
                      <SelectItem value="thesis">Thesis Template</SelectItem>
                      <SelectItem value="conference">Conference Template</SelectItem>
                    </SelectContent>
                  </Select>
                  <FormDescription>
                    Choose the thesis layout design style for the thesis
                  </FormDescription>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="csl_style"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Citation Style</FormLabel>
                  <Select defaultValue={field.value} onValueChange={field.onChange}>
                    <FormControl>
                      <SelectTrigger>
                        <SelectValue placeholder="Select citation style" />
                      </SelectTrigger>
                    </FormControl>
                    <SelectContent>
                      <SelectItem value="ieee">IEEE</SelectItem>
                      <SelectItem value="nature">Nature</SelectItem>
                      <SelectItem value="apa-numeric">APA Numeric</SelectItem>
                    </SelectContent>
                  </Select>
                  <FormDescription>
                    Set the format standard for references and citations
                  </FormDescription>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="language"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Language</FormLabel>
                  <Select defaultValue={field.value} onValueChange={field.onChange}>
                    <FormControl>
                      <SelectTrigger>
                        <SelectValue placeholder="Select language" />
                      </SelectTrigger>
                    </FormControl>
                    <SelectContent>
                      <SelectItem value="zh-TW">Chinese (Traditional)</SelectItem>
                      <SelectItem value="en">English</SelectItem>
                    </SelectContent>
                  </Select>
                  <FormDescription>
                    Controls predefined label text in the LaTeX template (e.g. Table of Contents vs
                    目錄)
                  </FormDescription>
                  <FormMessage />
                </FormItem>
              )}
            />

            <div className="flex justify-end">
              <Button disabled={form.formState.isSubmitting} type="submit">
                {form.formState.isSubmitting ? "Saving..." : "Save Settings"}
              </Button>
            </div>
          </form>
        </Form>
      </div>
    </div>
  )
}
