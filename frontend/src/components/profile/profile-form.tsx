"use client"

import Image from "next/image"
import { useState, type FormEvent } from "react"

import { FormField } from "@/components/auth/form-field"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { NativeSelect } from "@/components/ui/native-select"
import { useI18n } from "@/hooks/use-i18n"
import { useUpdateProfile } from "@/hooks/use-profile"
import { ApiError } from "@/lib/api"
import { GENDERS, LANGUAGES, SCHOOL_YEARS, initials } from "@/lib/auth"
import { profileFormSchema, type Profile, type ProfileFormValues } from "@/lib/profile"

type FieldErrors = Partial<Record<keyof ProfileFormValues, string>>

function formValues(profile: Profile): ProfileFormValues {
  return {
    name: profile.name,
    school_year: String(profile.school_year ?? "") as ProfileFormValues["school_year"],
    gender: profile.gender ?? "",
    preferred_language: profile.preferred_language,
  }
}

export function ProfileForm({ profile }: { profile: Profile }) {
  const [values, setValues] = useState(() => formValues(profile))
  const [errors, setErrors] = useState<FieldErrors>({})
  const [feedback, setFeedback] = useState("")
  const mutation = useUpdateProfile()
  const { t, tr } = useI18n()

  function change<K extends keyof ProfileFormValues>(field: K, value: ProfileFormValues[K]) {
    setValues((current) => ({ ...current, [field]: value }))
    setErrors((current) => ({ ...current, [field]: undefined }))
    setFeedback("")
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setFeedback("")
    const parsed = profileFormSchema.safeParse(values)
    if (!parsed.success) {
      const fields: FieldErrors = {}
      for (const issue of parsed.error.issues) {
        fields[issue.path[0] as keyof ProfileFormValues] = issue.message
      }
      setErrors(fields)
      document.getElementById("perfil-" + String(parsed.error.issues[0]?.path[0]))?.focus()
      return
    }
    setErrors({})
    mutation.mutate(parsed.data, {
      onSuccess: (saved) => {
        setValues(formValues(saved))
        setFeedback(t("Dados guardados."))
      },
      onError: (error) => {
        if (error instanceof ApiError && error.field && error.field in values) {
          setErrors({ [error.field]: tr(error.message) })
          document.getElementById("perfil-" + error.field)?.focus()
        }
        setFeedback(
          error instanceof ApiError
            ? tr(error.message)
            : t("Não foi possível guardar. Tenta novamente."),
        )
      },
    })
  }

  return (
    <div className="grid gap-8">
      <div className="flex items-center gap-4">
        {profile.photo_url ? (
          <Image
            src={profile.photo_url}
            alt={t("Fotografia de {name}", { name: profile.name })}
            width={64}
            height={64}
            className="size-16 rounded-full object-cover"
          />
        ) : (
          <span
            aria-hidden="true"
            className="flex size-16 shrink-0 items-center justify-center rounded-full bg-secondary text-xl font-semibold text-secondary-foreground"
          >
            {initials(profile.name)}
          </span>
        )}
        <p className="min-w-0 text-xl font-semibold break-words">{profile.name}</p>
      </div>
      <Card>
        <CardContent>
          <form
            onSubmit={submit}
            noValidate
            aria-label={t("Dados pessoais")}
            className="grid gap-5"
          >
            <fieldset disabled={mutation.isPending} className="grid min-w-0 gap-5 sm:grid-cols-2">
              <legend className="sr-only">{t("Dados pessoais")}</legend>
              <FormField
                id="perfil-name"
                label={t("Nome")}
                error={errors.name}
                className="sm:col-span-2"
              >
                {(control) => (
                  <Input
                    {...control}
                    className="h-11"
                    autoComplete="name"
                    value={values.name}
                    onChange={(e) => change("name", e.target.value)}
                  />
                )}
              </FormField>
              <FormField id="perfil-email" label={t("Email")}>
                {(control) => (
                  <Input
                    {...control}
                    className="h-11"
                    type="email"
                    autoComplete="email"
                    value={profile.email}
                    readOnly
                  />
                )}
              </FormField>
              <FormField
                id="perfil-nascimento"
                label={t("Data de nascimento")}
                help={t("Para corrigir esta data, contacta a administração.")}
              >
                {(control) => (
                  <Input
                    {...control}
                    className="h-11"
                    type="date"
                    value={profile.birth_date}
                    readOnly
                  />
                )}
              </FormField>
              <FormField
                id="perfil-school_year"
                label={t("Ano de escolaridade")}
                error={errors.school_year}
              >
                {(control) => (
                  <NativeSelect
                    {...control}
                    className="h-11"
                    value={values.school_year}
                    onChange={(e) =>
                      change("school_year", e.target.value as ProfileFormValues["school_year"])
                    }
                  >
                    <option value="" disabled={profile.school_year !== null}>
                      {t("Não indicado")}
                    </option>
                    {SCHOOL_YEARS.map((year) => (
                      <option key={year} value={String(year)}>
                        {t("{year}.º ano", { year })}
                      </option>
                    ))}
                  </NativeSelect>
                )}
              </FormField>
              <FormField id="perfil-gender" label={t("Género")} error={errors.gender}>
                {(control) => (
                  <NativeSelect
                    {...control}
                    className="h-11"
                    value={values.gender}
                    onChange={(e) =>
                      change("gender", e.target.value as ProfileFormValues["gender"])
                    }
                  >
                    <option value="">{t("Não indicado")}</option>
                    {GENDERS.map((gender) => (
                      <option key={gender.value} value={gender.value}>
                        {t(gender.label)}
                      </option>
                    ))}
                  </NativeSelect>
                )}
              </FormField>
              <FormField
                id="perfil-preferred_language"
                label={t("Idioma preferido")}
                error={errors.preferred_language}
              >
                {(control) => (
                  <NativeSelect
                    {...control}
                    className="h-11"
                    value={values.preferred_language}
                    onChange={(e) =>
                      change(
                        "preferred_language",
                        e.target.value as ProfileFormValues["preferred_language"],
                      )
                    }
                  >
                    {LANGUAGES.map((language) => (
                      <option key={language.value} value={language.value}>
                        {language.label}
                      </option>
                    ))}
                  </NativeSelect>
                )}
              </FormField>
            </fieldset>
            {feedback && (
              <p
                role={mutation.isError ? "alert" : "status"}
                className={mutation.isError ? "text-destructive" : "text-success"}
              >
                {feedback}
              </p>
            )}
            <Button className="h-11 justify-self-start" type="submit" disabled={mutation.isPending}>
              {mutation.isPending ? t("A guardar…") : t("Guardar alterações")}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  )
}
