"use client"

import { Info, LoaderCircle } from "lucide-react"
import Link from "next/link"
import { useState, type FormEvent } from "react"

import { FormField } from "@/components/auth/form-field"
import { PasswordInput } from "@/components/auth/password-input"
import { RegisterSuccess } from "@/components/auth/register-success"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { Checkbox } from "@/components/ui/checkbox"
import { Input } from "@/components/ui/input"
import { NativeSelect, NativeSelectOption } from "@/components/ui/native-select"
import { useI18n } from "@/hooks/use-i18n"
import { useRegister } from "@/hooks/use-register"
import { ApiError } from "@/lib/api"
import {
  GENDERS,
  LANGUAGES,
  SCHOOL_YEARS,
  ageOn,
  parseDate,
  registerApiFields,
  registerFormSchema,
  toRegisterRequest,
  type RegisterFormField,
  type RegisterFormValues,
} from "@/lib/auth"

const initialValues: RegisterFormValues = {
  name: "",
  email: "",
  password: "",
  birthDate: "",
  schoolYear: "",
  gender: "",
  language: "pt",
  guardianEmail: "",
  privacyAccepted: false,
}

/** Identificadores dos controlos, pela ordem do formulário (para focar o primeiro erro). */
const fieldIds: Record<RegisterFormField, string> = {
  name: "registo-nome",
  email: "registo-email",
  password: "registo-palavra-passe",
  birthDate: "registo-data-nascimento",
  schoolYear: "registo-ano",
  gender: "registo-genero",
  language: "registo-idioma",
  guardianEmail: "registo-email-encarregado",
  privacyAccepted: "registo-politica",
}

type FieldErrors = Partial<Record<RegisterFormField, string>>

function validate(values: RegisterFormValues): FieldErrors {
  const result = registerFormSchema.safeParse(values)
  if (result.success) return {}
  const errors: FieldErrors = {}
  for (const issue of result.error.issues) {
    const field = issue.path[0] as RegisterFormField
    errors[field] ??= issue.message
  }
  return errors
}

function focusField(field: RegisterFormField) {
  document.getElementById(fieldIds[field])?.focus()
}

/** Formulário de registo (UC01), com o pedido de consentimento parental para menores (UC03). */
export function RegisterForm() {
  const [values, setValues] = useState(initialValues)
  const [submitted, setSubmitted] = useState(false)
  const [apiErrors, setApiErrors] = useState<FieldErrors>({})
  const [emailInUse, setEmailInUse] = useState(false)
  const [formError, setFormError] = useState<string | null>(null)
  const register = useRegister()
  const { t, tr } = useI18n()

  // Depois da primeira tentativa, os erros atualizam-se enquanto a pessoa corrige.
  const errors: FieldErrors = { ...(submitted ? validate(values) : {}), ...apiErrors }

  const birthDate = parseDate(values.birthDate)
  const age = birthDate && birthDate <= new Date() ? ageOn(birthDate) : null
  const minor = age !== null && age < 18

  function update<K extends RegisterFormField>(field: K, value: RegisterFormValues[K]) {
    setValues((current) => ({ ...current, [field]: value }))
    if (apiErrors[field]) {
      setApiErrors((current) => {
        const next = { ...current }
        delete next[field]
        return next
      })
    }
    if (field === "email") setEmailInUse(false)
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitted(true)
    setFormError(null)

    const clientErrors = validate(values)
    const firstInvalid = (Object.keys(fieldIds) as RegisterFormField[]).find((f) => clientErrors[f])
    if (firstInvalid) {
      focusField(firstInvalid)
      return
    }

    register.mutate(toRegisterRequest(values), {
      onError: (error) => {
        const field =
          error instanceof ApiError && error.field ? registerApiFields[error.field] : undefined
        if (error instanceof ApiError && field) {
          setApiErrors({ [field]: error.message })
          setEmailInUse(error.code === "email_in_use")
          focusField(field)
        } else {
          setFormError(
            error instanceof ApiError
              ? tr(error.message)
              : t("Não foi possível criar a conta. Verifica a ligação e tenta novamente."),
          )
        }
      },
    })
  }

  if (register.isSuccess) return <RegisterSuccess result={register.data} />

  const pending = register.isPending

  return (
    <Card>
      <CardContent>
        <form
          noValidate
          onSubmit={handleSubmit}
          className="grid gap-5"
          aria-label={t("Criar conta")}
        >
          {formError ? (
            <Alert variant="destructive">
              <AlertTitle>{t("Não foi possível criar a conta")}</AlertTitle>
              <AlertDescription>{formError}</AlertDescription>
            </Alert>
          ) : null}

          <FormField id={fieldIds.name} label={t("Nome")} error={errors.name}>
            {(control) => (
              <Input
                {...control}
                className="h-11"
                autoComplete="name"
                value={values.name}
                onChange={(e) => update("name", e.target.value)}
              />
            )}
          </FormField>

          <FormField
            id={fieldIds.email}
            label={t("Email")}
            error={
              errors.email ? (
                <>
                  {errors.email}
                  {emailInUse ? (
                    <>
                      {" "}
                      <Link href="/entrar" className="font-medium underline underline-offset-4">
                        {t("Entrar com este email")}
                      </Link>
                      {t(
                        ". Se não te lembras da palavra-passe, podes recuperá-la na página de entrada.",
                      )}
                    </>
                  ) : null}
                </>
              ) : undefined
            }
          >
            {(control) => (
              <Input
                {...control}
                type="email"
                inputMode="email"
                className="h-11"
                autoComplete="email"
                value={values.email}
                onChange={(e) => update("email", e.target.value)}
              />
            )}
          </FormField>

          <FormField
            id={fieldIds.password}
            label={t("Palavra-passe")}
            help={t("Pelo menos 8 caracteres, com letras e números.")}
            error={errors.password}
          >
            {(control) => (
              <PasswordInput
                {...control}
                className="h-11"
                autoComplete="new-password"
                value={values.password}
                onChange={(e) => update("password", e.target.value)}
              />
            )}
          </FormField>

          <div className="grid gap-5 sm:grid-cols-2">
            <FormField
              id={fieldIds.birthDate}
              label={t("Data de nascimento")}
              help={
                age !== null && age >= 0
                  ? age === 1
                    ? t("Tens 1 ano.")
                    : t("Tens {age} anos.", { age })
                  : undefined
              }
              error={errors.birthDate}
            >
              {(control) => (
                <Input
                  {...control}
                  type="date"
                  className="h-11"
                  autoComplete="bday"
                  max={new Date().toISOString().slice(0, 10)}
                  value={values.birthDate}
                  onChange={(e) => update("birthDate", e.target.value)}
                />
              )}
            </FormField>

            <FormField
              id={fieldIds.schoolYear}
              label={t("Ano de escolaridade")}
              error={errors.schoolYear}
            >
              {(control) => (
                <NativeSelect
                  {...control}
                  className="h-11"
                  value={values.schoolYear}
                  onChange={(e) => update("schoolYear", e.target.value)}
                >
                  <NativeSelectOption value="">{t("Escolhe o ano")}</NativeSelectOption>
                  {SCHOOL_YEARS.map((year) => (
                    <NativeSelectOption key={year} value={String(year)}>
                      {t("{year}.º ano", { year })}
                    </NativeSelectOption>
                  ))}
                </NativeSelect>
              )}
            </FormField>

            <FormField id={fieldIds.gender} label={t("Género (opcional)")} error={errors.gender}>
              {(control) => (
                <NativeSelect
                  {...control}
                  className="h-11"
                  value={values.gender}
                  onChange={(e) => update("gender", e.target.value)}
                >
                  <NativeSelectOption value="">{t("Não indicar")}</NativeSelectOption>
                  {GENDERS.map((g) => (
                    <NativeSelectOption key={g.value} value={g.value}>
                      {t(g.label)}
                    </NativeSelectOption>
                  ))}
                </NativeSelect>
              )}
            </FormField>

            <FormField id={fieldIds.language} label={t("Idioma")} error={errors.language}>
              {(control) => (
                <NativeSelect
                  {...control}
                  className="h-11"
                  value={values.language}
                  onChange={(e) =>
                    update("language", e.target.value as RegisterFormValues["language"])
                  }
                >
                  {LANGUAGES.map((l) => (
                    <NativeSelectOption key={l.value} value={l.value} lang={l.value}>
                      {l.label}
                    </NativeSelectOption>
                  ))}
                </NativeSelect>
              )}
            </FormField>
          </div>

          {minor ? (
            <fieldset className="grid gap-4 rounded-lg bg-muted p-4">
              <legend className="sr-only">{t("Encarregado de educação")}</legend>
              <Alert variant="info" role="status">
                <Info aria-hidden="true" />
                <AlertTitle>
                  {t("Precisas da autorização do teu encarregado de educação")}
                </AlertTitle>
                <AlertDescription>
                  {t(
                    "Como tens menos de 18 anos, enviamos-lhe um email a pedir autorização. A conta só fica ativa depois de ele aceitar.",
                  )}
                </AlertDescription>
              </Alert>
              <FormField
                id={fieldIds.guardianEmail}
                label={t("Email do encarregado de educação")}
                help={t("Tem de ser diferente do teu email.")}
                error={errors.guardianEmail}
              >
                {(control) => (
                  <Input
                    {...control}
                    type="email"
                    inputMode="email"
                    className="h-11 bg-card"
                    autoComplete="off"
                    value={values.guardianEmail}
                    onChange={(e) => update("guardianEmail", e.target.value)}
                  />
                )}
              </FormField>
            </fieldset>
          ) : null}

          <details className="rounded-lg border p-4 text-sm">
            <summary className="cursor-pointer font-medium">
              {t("O que fazemos com os teus dados")}
            </summary>
            <ul className="mt-3 grid list-disc gap-1 pl-5 text-muted-foreground">
              <li>
                {t(
                  "Guardamos o nome, o email, a data de nascimento, o ano de escolaridade e, se o indicares, o género.",
                )}
              </li>
              <li>
                {t(
                  "Usamos estes dados para a tua conta e para medir a aprendizagem, sem te identificar.",
                )}
              </li>
              <li>
                {t(
                  "Se tiveres menos de 18 anos, o email do encarregado de educação serve só para o pedido de autorização.",
                )}
              </li>
              <li>{t("Podes pedir a exportação ou a eliminação dos teus dados no perfil.")}</li>
            </ul>
          </details>

          <FormField id={fieldIds.privacyAccepted} error={errors.privacyAccepted}>
            {(control) => (
              <div className="flex items-start gap-3">
                <Checkbox
                  {...control}
                  className="mt-0.5 size-5"
                  checked={values.privacyAccepted}
                  onCheckedChange={(checked) => update("privacyAccepted", checked === true)}
                />
                <label htmlFor={fieldIds.privacyAccepted} className="text-sm leading-snug">
                  {t("Li e aceito a política de privacidade.")}
                </label>
              </div>
            )}
          </FormField>

          <Button type="submit" size="lg" className="h-11 w-full" disabled={pending}>
            {pending ? <LoaderCircle className="animate-spin" aria-hidden="true" /> : null}
            {pending ? t("A criar a conta…") : t("Criar conta")}
          </Button>

          <p className="text-center text-sm text-muted-foreground">
            {t("Já tens conta?")}{" "}
            <Link href="/entrar" className="font-medium text-primary underline underline-offset-4">
              {t("Entrar")}
            </Link>
          </p>
        </form>
      </CardContent>
    </Card>
  )
}
