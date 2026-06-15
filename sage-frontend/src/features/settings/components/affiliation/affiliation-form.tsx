"use client"

import { useEffect } from "react"

import { Loader2, Save } from "lucide-react"
import { useTranslations } from "next-intl"
import { useForm } from "react-hook-form"

import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Field, FieldDescription, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Skeleton } from "@/components/ui/skeleton"
import type {
  AffiliationResponse,
  AffiliationUpdateRequest,
} from "@/features/settings/types/affiliation"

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

export function AffiliationForm({
  affiliation,
  isLoading,
  upsertAffiliation,
  isUpserting,
}: AffiliationFormProps) {
  const t = useTranslations("settings.affiliation")
  const tCommon = useTranslations("common")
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
    if (affiliation != null) {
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
        {affiliation == null ? (
          <Alert>
            <AlertDescription>{t("notSetUpAlert")}</AlertDescription>
          </Alert>
        ) : null}

        <Field data-invalid={errors.institution != null ? true : undefined}>
          <FieldLabel htmlFor="institution">{t("institutionLabel")}</FieldLabel>
          <Input
            aria-invalid={Boolean(errors.institution)}
            id="institution"
            placeholder={t("institutionPlaceholder")}
            {...register("institution", { required: t("institutionRequired") })}
          />
          {errors.institution != null ? (
            <FieldError errors={[errors.institution]} />
          ) : (
            <FieldDescription>{t("institutionDescription")}</FieldDescription>
          )}
        </Field>

        <Field data-invalid={errors.college != null ? true : undefined}>
          <FieldLabel htmlFor="college">{t("collegeLabel")}</FieldLabel>
          <Input
            aria-invalid={Boolean(errors.college)}
            id="college"
            placeholder={t("collegePlaceholder")}
            {...register("college", { required: t("collegeRequired") })}
          />
          {errors.college != null ? (
            <FieldError errors={[errors.college]} />
          ) : (
            <FieldDescription>{t("collegeDescription")}</FieldDescription>
          )}
        </Field>

        <Field data-invalid={errors.department != null ? true : undefined}>
          <FieldLabel htmlFor="department">{t("departmentLabel")}</FieldLabel>
          <Input
            aria-invalid={Boolean(errors.department)}
            id="department"
            placeholder={t("departmentPlaceholder")}
            {...register("department", { required: t("departmentRequired") })}
          />
          {errors.department != null ? (
            <FieldError errors={[errors.department]} />
          ) : (
            <FieldDescription>{t("departmentDescription")}</FieldDescription>
          )}
        </Field>

        <Field>
          <FieldLabel htmlFor="student-id">{t("studentIdLabel")}</FieldLabel>
          <Input
            id="student-id"
            placeholder={t("studentIdPlaceholder")}
            {...register("student_id")}
          />
          <FieldDescription>{t("studentIdDescription")}</FieldDescription>
        </Field>

        <Field orientation="horizontal">
          <Button disabled={isUpserting} type="submit">
            {isUpserting ? (
              <>
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                {tCommon("saving")}
              </>
            ) : (
              <>
                <Save className="mr-2 h-4 w-4" />
                {t("saveButton")}
              </>
            )}
          </Button>
        </Field>
      </FieldGroup>
    </form>
  )
}
