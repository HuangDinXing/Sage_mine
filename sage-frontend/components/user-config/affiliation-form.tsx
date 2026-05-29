"use client"

import { useEffect } from "react"

import { Loader2, Save } from "lucide-react"
import { useForm } from "react-hook-form"

import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import {
  Form,
  FormControl,
  FormDescription,
  FormItem,
  FormLabel,
  FormMessage,
} from "@/components/ui/form"
import { Input } from "@/components/ui/input"
import { Skeleton } from "@/components/ui/skeleton"
import type { AffiliationResponse, AffiliationUpdateRequest } from "@/types/affiliation"

interface AffiliationFormValues {
  institution: string
  college: string
  department: string
  student_id: string
}

interface AffiliationFormProps {
  affiliation: AffiliationResponse | null | undefined
  isLoading: boolean
  upsertAffiliation: (data: AffiliationUpdateRequest) => Promise<AffiliationResponse>
  isUpserting: boolean
}

export default function AffiliationForm({
  affiliation,
  isLoading,
  upsertAffiliation,
  isUpserting,
}: AffiliationFormProps) {
  const form = useForm<AffiliationFormValues>({
    defaultValues: {
      institution: "",
      college: "",
      department: "",
      student_id: "",
    },
  })

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = form

  useEffect(() => {
    if (affiliation) {
      reset({
        institution: affiliation.institution,
        college: affiliation.college,
        department: affiliation.department,
        student_id: affiliation.student_id ?? "",
      })
    }
  }, [affiliation, reset])

  const onSubmit = async (values: AffiliationFormValues) => {
    await upsertAffiliation({
      institution: values.institution,
      college: values.college,
      department: values.department,
      student_id: values.student_id.trim() === "" ? null : values.student_id.trim(),
    })
  }

  if (isLoading) {
    return (
      <div className="space-y-4">
        <Skeleton className="h-10 w-full" />
        <Skeleton className="h-10 w-full" />
        <Skeleton className="h-10 w-full" />
        <Skeleton className="h-10 w-full" />
        <Skeleton className="h-10 w-full" />
      </div>
    )
  }

  return (
    <Form {...form}>
      <form className="space-y-4" onSubmit={handleSubmit(onSubmit)}>
        {!affiliation && (
          <Alert>
            <AlertDescription>
              You haven&apos;t set up your affiliation yet. Fill in the form below to add your
              institution information.
            </AlertDescription>
          </Alert>
        )}
        <FormItem>
          <FormLabel>Institution</FormLabel>
          <FormControl>
            <Input
              placeholder="e.g. National Taiwan University"
              {...register("institution", { required: "Institution is required" })}
            />
          </FormControl>
          {errors.institution ? (
            <FormMessage>{errors.institution.message}</FormMessage>
          ) : (
            <FormDescription>The name of your school or organization</FormDescription>
          )}
        </FormItem>

        <FormItem>
          <FormLabel>College</FormLabel>
          <FormControl>
            <Input
              placeholder="e.g. College of Electrical Engineering and Computer Science"
              {...register("college", { required: "College is required" })}
            />
          </FormControl>
          {errors.college ? (
            <FormMessage>{errors.college.message}</FormMessage>
          ) : (
            <FormDescription>The college or faculty you belong to</FormDescription>
          )}
        </FormItem>

        <FormItem>
          <FormLabel>Department</FormLabel>
          <FormControl>
            <Input
              placeholder="e.g. Department of Computer Science and Information Engineering"
              {...register("department", { required: "Department is required" })}
            />
          </FormControl>
          {errors.department ? (
            <FormMessage>{errors.department.message}</FormMessage>
          ) : (
            <FormDescription>Your department or research group</FormDescription>
          )}
        </FormItem>

        <FormItem>
          <FormLabel>Student ID (optional)</FormLabel>
          <FormControl>
            <Input placeholder="e.g. B10902001" {...register("student_id")} />
          </FormControl>
          <FormDescription>Leave blank if you are not a student</FormDescription>
        </FormItem>

        <Button className="w-full" disabled={isUpserting} type="submit">
          {isUpserting ? (
            <>
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              Saving...
            </>
          ) : (
            <>
              <Save className="mr-2 h-4 w-4" />
              Save Affiliation
            </>
          )}
        </Button>
      </form>
    </Form>
  )
}
