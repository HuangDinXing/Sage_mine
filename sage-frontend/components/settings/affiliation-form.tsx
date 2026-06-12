"use client"

import { useEffect } from "react"

import { Loader2, Save } from "lucide-react"
import { useForm } from "react-hook-form"

import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Field, FieldDescription, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field"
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
  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<AffiliationFormValues>({
    defaultValues: {
      institution: "",
      college: "",
      department: "",
      student_id: "",
    },
  })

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
    <form onSubmit={handleSubmit(onSubmit)}>
      <FieldGroup>
        {!affiliation ? (
          <Alert>
            <AlertDescription>
              You haven&apos;t set up your affiliation yet. Fill in the form below to add your
              institution information.
            </AlertDescription>
          </Alert>
        ) : null}

        <Field data-invalid={errors.institution ? true : undefined}>
          <FieldLabel htmlFor="institution">Institution</FieldLabel>
          <Input
            aria-invalid={Boolean(errors.institution)}
            id="institution"
            placeholder="e.g. National Taiwan University"
            {...register("institution", { required: "Institution is required" })}
          />
          {errors.institution ? (
            <FieldError errors={[errors.institution]} />
          ) : (
            <FieldDescription>The name of your school or organization</FieldDescription>
          )}
        </Field>

        <Field data-invalid={errors.college ? true : undefined}>
          <FieldLabel htmlFor="college">College</FieldLabel>
          <Input
            aria-invalid={Boolean(errors.college)}
            id="college"
            placeholder="e.g. College of Electrical Engineering and Computer Science"
            {...register("college", { required: "College is required" })}
          />
          {errors.college ? (
            <FieldError errors={[errors.college]} />
          ) : (
            <FieldDescription>The college or faculty you belong to</FieldDescription>
          )}
        </Field>

        <Field data-invalid={errors.department ? true : undefined}>
          <FieldLabel htmlFor="department">Department</FieldLabel>
          <Input
            aria-invalid={Boolean(errors.department)}
            id="department"
            placeholder="e.g. Department of Computer Science and Information Engineering"
            {...register("department", { required: "Department is required" })}
          />
          {errors.department ? (
            <FieldError errors={[errors.department]} />
          ) : (
            <FieldDescription>Your department or research group</FieldDescription>
          )}
        </Field>

        <Field>
          <FieldLabel htmlFor="student-id">Student ID (optional)</FieldLabel>
          <Input id="student-id" placeholder="e.g. B10902001" {...register("student_id")} />
          <FieldDescription>Leave blank if you are not a student</FieldDescription>
        </Field>

        <Field orientation="horizontal">
          <Button disabled={isUpserting} type="submit">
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
        </Field>
      </FieldGroup>
    </form>
  )
}
