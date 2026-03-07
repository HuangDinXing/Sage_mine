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
        title: "Metadata Updated",
        description: "Thesis metadata has been successfully saved",
      })
    } else {
      toast({
        title: "Update Failed",
        description: "Unable to update metadata, please try again later",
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
              name="advisor"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Advisor</FormLabel>
                  <FormControl>
                    <Input placeholder="Enter advisor name" {...field} />
                  </FormControl>
                  <FormDescription>The thesis advisor or supervisor</FormDescription>
                  <FormMessage />
                </FormItem>
              )}
            />

            <FormField
              control={form.control}
              name="doi"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>DOI</FormLabel>
                  <FormControl>
                    <Input placeholder="Enter DOI" {...field} />
                  </FormControl>
                  <FormDescription>Digital Object Identifier for the thesis</FormDescription>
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
                    <FormLabel>Defense Year</FormLabel>
                    <FormControl>
                      <Input placeholder="e.g. 2026" {...field} />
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
                    <FormLabel>Defense Month</FormLabel>
                    <FormControl>
                      <Input placeholder="e.g. 6" {...field} />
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
                    <FormLabel>Defense Day</FormLabel>
                    <FormControl>
                      <Input placeholder="e.g. 15" {...field} />
                    </FormControl>
                    <FormMessage />
                  </FormItem>
                )}
              />
            </div>

            <div className="flex justify-end">
              <Button disabled={form.formState.isSubmitting} type="submit">
                {form.formState.isSubmitting ? "Saving..." : "Save Metadata"}
              </Button>
            </div>
          </form>
        </Form>
      </div>
    </div>
  )
}
