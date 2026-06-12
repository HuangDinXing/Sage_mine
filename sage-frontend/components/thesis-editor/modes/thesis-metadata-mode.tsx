"use client"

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
import { Input } from "@/components/ui/input"
import { useThesisApi } from "@/hooks/use-thesis-api"
import { useToast } from "@/hooks/use-toast"
import type { ThesisMetadataUpdate } from "@/types/models"

const thesisMetadataSchema = z.object({
  advisor: z.string(),
  doi: z.string(),
  defense_year: z.string(),
  defense_month: z.string(),
  defense_day: z.string(),
})

type ThesisMetadataFormData = z.infer<typeof thesisMetadataSchema>

const DEFAULT_METADATA: ThesisMetadataFormData = {
  advisor: "",
  doi: "",
  defense_year: "",
  defense_month: "",
  defense_day: "",
}

export function ThesisMetadataMode() {
  const t = useTranslations("thesisEditor.modes")
  const tShared = useTranslations("thesisEditor.shared")
  const tCommon = useTranslations("common")
  const tToasts = useTranslations("toasts")
  const { thesis } = useThesisDataContext()
  const { updateThesisMetadata } = useThesisApi()
  const { toast } = useToast()

  const form = useForm<ThesisMetadataFormData>({
    resolver: zodResolver(thesisMetadataSchema),
    defaultValues: thesis?.thesis_metadata
      ? {
          advisor: thesis.thesis_metadata.advisor ?? "",
          doi: thesis.thesis_metadata.doi ?? "",
          defense_year: thesis.thesis_metadata.defense_year ?? "",
          defense_month: thesis.thesis_metadata.defense_month ?? "",
          defense_day: thesis.thesis_metadata.defense_day ?? "",
        }
      : DEFAULT_METADATA,
  })

  const onSubmit = async (data: ThesisMetadataFormData) => {
    if (!thesis) return

    const success = await updateThesisMetadata(thesis.id, data as ThesisMetadataUpdate)

    if (success) {
      toast({
        title: tToasts("metadataUpdatedTitle"),
        description: tToasts("metadataUpdatedDescription"),
      })
    } else {
      toast({
        title: tToasts("updateFailedTitle"),
        description: tToasts("metadataUpdateFailedDescription"),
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
              name="advisor"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>{t("advisorLabel")}</FormLabel>
                  <FormControl>
                    <Input placeholder={t("advisorPlaceholder")} {...field} />
                  </FormControl>
                  <FormDescription>{t("advisorDescription")}</FormDescription>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="doi"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>{t("doiLabel")}</FormLabel>
                  <FormControl>
                    <Input placeholder={t("doiPlaceholder")} {...field} />
                  </FormControl>
                  <FormDescription>{t("doiDescription")}</FormDescription>
                  <FormMessage />
                </FormItem>
              )}
            />

            <div className="grid grid-cols-3 gap-4">
              <FormField
                control={form.control}
                name="defense_year"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>{t("defenseYearLabel")}</FormLabel>
                    <FormControl>
                      <Input placeholder={t("defenseYearPlaceholder")} {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="defense_month"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>{t("defenseMonthLabel")}</FormLabel>
                    <FormControl>
                      <Input placeholder={t("defenseMonthPlaceholder")} {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />

              <FormField
                control={form.control}
                name="defense_day"
                render={({ field }) => (
                  <FormItem>
                    <FormLabel>{t("defenseDayLabel")}</FormLabel>
                    <FormControl>
                      <Input placeholder={t("defenseDayPlaceholder")} {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>

            <div className="flex justify-end">
              <Button disabled={form.formState.isSubmitting} type="submit">
                {form.formState.isSubmitting ? tCommon("saving") : t("saveMetadata")}
              </Button>
            </div>
          </form>
        </Form>
      </div>
    </div>
  )
}
