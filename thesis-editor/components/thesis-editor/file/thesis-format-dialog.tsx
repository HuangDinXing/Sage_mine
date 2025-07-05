"use client"

import { useState } from "react"

import { zodResolver } from "@hookform/resolvers/zod"
import { useForm } from "react-hook-form"
import { z } from "zod"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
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
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { useThesisApi } from "@/hooks/use-thesis-api"
import { useToast } from "@/hooks/use-toast"
import type { Thesis, ThesisFormat, ThesisFormatUpdate } from "@/types/models"

const thesisFormatSchema = z.object({
  template_name: z.enum(["thesis", "conference"], {
    required_error: "Please select a template",
  }),
  csl_style: z.enum(["ieee", "nature", "apa-numeric"], {
    required_error: "Please select a citation style",
  }),
  figure_caption_prefix: z.string().min(1, "Figure caption prefix is required"),
  table_caption_prefix: z.string().min(1, "Table caption prefix is required"),
  equation_prefix: z.string().min(1, "Equation prefix is required"),
})

type ThesisFormatFormData = z.infer<typeof thesisFormatSchema>

const DEFAULT_FORMAT: ThesisFormatFormData = {
  template_name: "thesis",
  csl_style: "ieee",
  figure_caption_prefix: "圖",
  table_caption_prefix: "表",
  equation_prefix: "公式",
}

const getFormDefaultValues = (formatSettings: ThesisFormat): ThesisFormatFormData => {
  const isValidTemplate = (value: string): value is "thesis" | "conference" =>
    ["thesis", "conference"].includes(value)

  const isValidCslStyle = (value: string): value is "ieee" | "nature" | "apa-numeric" =>
    ["ieee", "nature", "apa-numeric"].includes(value)

  return {
    template_name: isValidTemplate(formatSettings.template_name)
      ? formatSettings.template_name
      : DEFAULT_FORMAT.template_name,
    csl_style: isValidCslStyle(formatSettings.csl_style)
      ? formatSettings.csl_style
      : DEFAULT_FORMAT.csl_style,
    figure_caption_prefix:
      formatSettings.figure_caption_prefix || DEFAULT_FORMAT.figure_caption_prefix,
    table_caption_prefix:
      formatSettings.table_caption_prefix || DEFAULT_FORMAT.table_caption_prefix,
    equation_prefix: formatSettings.equation_prefix || DEFAULT_FORMAT.equation_prefix,
  }
}

interface ThesisFormatDialogProps {
  thesis: Thesis
  trigger: React.ReactNode
}

export function ThesisFormatDialog({ thesis, trigger }: ThesisFormatDialogProps) {
  const [open, setOpen] = useState(false)
  const { updateThesisFormat } = useThesisApi()
  const { toast } = useToast()

  const form = useForm<ThesisFormatFormData>({
    resolver: zodResolver(thesisFormatSchema),
    defaultValues: getFormDefaultValues(thesis.format_settings),
  })

  const onSubmit = async (data: ThesisFormatFormData) => {
    const success = await updateThesisFormat(thesis.id, data as ThesisFormatUpdate)

    if (success) {
      toast({
        title: "Format Settings Updated",
        description: "Thesis format settings have been successfully saved",
      })
      setOpen(false)
    } else {
      toast({
        title: "Update Failed",
        description: "Unable to update format settings, please try again later",
        variant: "destructive",
      })
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>{trigger}</DialogTrigger>
      <DialogContent className="max-h-[80vh] w-[80vw] max-w-[600px] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Thesis Format Settings</DialogTitle>
          <DialogDescription>
            Customize thesis template, citation style, and figure/table caption prefixes.
          </DialogDescription>
        </DialogHeader>

        <Form {...form}>
          <form className="space-y-6" onSubmit={form.handleSubmit(onSubmit)}>
            <div className="grid grid-cols-1 gap-6 md:grid-cols-2">
              <div className="space-y-4">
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
              </div>

              <div className="space-y-4">
                <FormField
                  control={form.control}
                  name="figure_caption_prefix"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Figure Caption Prefix</FormLabel>
                      <FormControl>
                        <Input placeholder="Figure" {...field} />
                      </FormControl>
                      <FormDescription>
                        Prefix text for figure captions (e.g., Figure 1.1)
                      </FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="table_caption_prefix"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Table Caption Prefix</FormLabel>
                      <FormControl>
                        <Input placeholder="Table" {...field} />
                      </FormControl>
                      <FormDescription>
                        Prefix text for table captions (e.g., Table 1.1)
                      </FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />

                <FormField
                  control={form.control}
                  name="equation_prefix"
                  render={({ field }) => (
                    <FormItem>
                      <FormLabel>Equation Prefix</FormLabel>
                      <FormControl>
                        <Input placeholder="Equation" {...field} />
                      </FormControl>
                      <FormDescription>
                        Prefix text for mathematical equations (e.g., Equation 1.1)
                      </FormDescription>
                      <FormMessage />
                    </FormItem>
                  )}
                />
              </div>
            </div>

            <div className="flex justify-end space-x-2">
              <Button type="button" variant="outline" onClick={() => setOpen(false)}>
                Cancel
              </Button>
              <Button disabled={form.formState.isSubmitting} type="submit">
                {form.formState.isSubmitting ? "Saving..." : "Save"}
              </Button>
            </div>
          </form>
        </Form>
      </DialogContent>
    </Dialog>
  )
}
