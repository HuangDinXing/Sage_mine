"use client"

import { useMemo } from "react"

import { zodResolver } from "@hookform/resolvers/zod"
import { useTranslations } from "next-intl"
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

type TranslateFn = (key: string, values?: Record<string, string | number>) => string

const makeThesisSettingsSchema = (t: TranslateFn) =>
  z.object({
    template_name: z.enum(["thesis", "conference"], {
      required_error: t("selectTemplate"),
    }),
    csl_style: z.enum(["ieee", "nature", "apa-numeric"], {
      required_error: t("selectCitationStyle"),
    }),
    language: z.enum(["en", "zh-TW"], {
      required_error: t("selectLanguage"),
    }),
  })

type ThesisSettingsFormData = z.infer<ReturnType<typeof makeThesisSettingsSchema>>

const DEFAULT_SETTINGS: ThesisSettingsFormData = {
  template_name: "thesis",
  csl_style: "ieee",
  language: "zh-TW",
}

export function SettingsMode() {
  const t = useTranslations("thesisEditor.modes")
  const tShared = useTranslations("thesisEditor.shared")
  const tCommon = useTranslations("common")
  const tToasts = useTranslations("toasts")
  const tValidation = useTranslations("validation")
  const thesisSettingsSchema = useMemo(
    () => makeThesisSettingsSchema(tValidation),
    [tValidation]
  )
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
        title: tToasts("settingsUpdatedTitle"),
        description: tToasts("settingsUpdatedDescription"),
      })
    } else {
      toast({
        title: tToasts("updateFailedTitle"),
        description: tToasts("settingsUpdateFailedDescription"),
        variant: "destructive",
      })
    }
  }

  if (!thesis) {
    return (
      <div className="h-full flex-1 overflow-auto p-4">
        <div className="mx-auto max-w-3xl py-12 text-center">
          <p className="text-muted-foreground">{tShared("noThesisLoaded")}</p>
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
                  <FormLabel>{t("templateName")}</FormLabel>
                  <Select defaultValue={field.value} onValueChange={field.onChange}>
                    <FormControl>
                      <SelectTrigger>
                        <SelectValue placeholder={t("selectTemplate")} />
                      </SelectTrigger>
                    </FormControl>
                    <SelectContent>
                      <SelectItem value="thesis">{t("thesisTemplate")}</SelectItem>
                      <SelectItem value="conference">{t("conferenceTemplate")}</SelectItem>
                    </SelectContent>
                  </Select>
                  <FormDescription>{t("templateDescription")}</FormDescription>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="csl_style"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>{t("citationStyle")}</FormLabel>
                  <Select defaultValue={field.value} onValueChange={field.onChange}>
                    <FormControl>
                      <SelectTrigger>
                        <SelectValue placeholder={t("selectCitationStyle")} />
                      </SelectTrigger>
                    </FormControl>
                    <SelectContent>
                      <SelectItem value="ieee">{t("citationStyleIeee")}</SelectItem>
                      <SelectItem value="nature">{t("citationStyleNature")}</SelectItem>
                      <SelectItem value="apa-numeric">{t("citationStyleApaNumeric")}</SelectItem>
                    </SelectContent>
                  </Select>
                  <FormDescription>{t("citationStyleDescription")}</FormDescription>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="language"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>{t("languageLabel")}</FormLabel>
                  <Select defaultValue={field.value} onValueChange={field.onChange}>
                    <FormControl>
                      <SelectTrigger>
                        <SelectValue placeholder={t("selectLanguage")} />
                      </SelectTrigger>
                    </FormControl>
                    <SelectContent>
                      <SelectItem value="zh-TW">{t("languageZhTw")}</SelectItem>
                      <SelectItem value="en">{t("languageEn")}</SelectItem>
                    </SelectContent>
                  </Select>
                  <FormDescription>{t("languageDescription")}</FormDescription>
                  <FormMessage />
                </FormItem>
              )}
            />

            <div className="flex justify-end">
              <Button disabled={form.formState.isSubmitting} type="submit">
                {form.formState.isSubmitting ? tCommon("saving") : t("saveSettings")}
              </Button>
            </div>
          </form>
        </Form>
      </div>
    </div>
  )
}
