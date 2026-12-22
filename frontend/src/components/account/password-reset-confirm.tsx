"use client"

import { KeyRound, LoaderCircle, LogIn } from "lucide-react"
import Link from "next/link"
import { useSearchParams } from "next/navigation"
import { useState, type FormEvent } from "react"

import { FormField } from "@/components/auth/form-field"
import { PasswordInput } from "@/components/auth/password-input"
import { LinkResult } from "@/components/account/link-result"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { useConfirmPasswordReset } from "@/hooks/use-account"
import { useI18n } from "@/hooks/use-i18n"
import { newPasswordSchema, type NewPasswordValues } from "@/lib/account"
import { ApiError } from "@/lib/api"

type Field = keyof NewPasswordValues

const ids: Record<Field, string> = {
  password: "nova-palavra-passe",
  confirmation: "nova-palavra-passe-confirmacao",
}

/**
 * Palavra-passe nova (UC08): o link do email abre /recuperar-palavra-passe/nova?token=...
 * O link vale 1 hora e só se usa uma vez; a palavra-passe nova termina as outras sessões.
 */
export function PasswordResetConfirm() {
  const token = useSearchParams().get("token")
  const { t, tr } = useI18n()
  const reset = useConfirmPasswordReset(token ?? "")
  const [values, setValues] = useState<NewPasswordValues>({ password: "", confirmation: "" })
  const [submitted, setSubmitted] = useState(false)

  const parsed = newPasswordSchema.safeParse(values)
  const errors: Partial<Record<Field, string>> = {}
  if (submitted && !parsed.success) {
    for (const issue of parsed.error.issues) errors[issue.path[0] as Field] ??= issue.message
  }
  const apiError = reset.error instanceof ApiError ? reset.error : null
  if (apiError?.field === "password") errors.password ??= apiError.message

  const requestAgain = (
    <Button asChild size="lg" className="h-11">
      <Link href="/recuperar-palavra-passe">{t("Pedir um link novo")}</Link>
    </Button>
  )

  if (!token || apiError?.code === "invalid_token") {
    return (
      <LinkResult tone="error" title={t("Link inválido")} actions={requestAgain}>
        <p>{t("O link não é válido, já foi usado ou já expirou (vale 1 hora).")}</p>
      </LinkResult>
    )
  }

  if (reset.isSuccess) {
    return (
      <LinkResult
        tone="success"
        title={t("Palavra-passe alterada")}
        actions={
          <Button asChild size="lg" className="h-11">
            <Link href="/entrar">
              <LogIn aria-hidden="true" />
              {t("Entrar")}
            </Link>
          </Button>
        }
      >
        <p>{t("Já podes entrar com a palavra-passe nova.")}</p>
        <p>{t("Por segurança, terminámos as sessões abertas noutros dispositivos.")}</p>
      </LinkResult>
    )
  }

  function update(field: Field, value: string) {
    setValues((current) => ({ ...current, [field]: value }))
    if (reset.isError) reset.reset()
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitted(true)
    if (!parsed.success) {
      const first = parsed.error.issues[0]?.path[0] as Field
      document.getElementById(ids[first])?.focus()
      return
    }
    reset.mutate(parsed.data.password)
  }

  return (
    <Card>
      <CardContent>
        <form noValidate onSubmit={submit} className="grid gap-5" aria-labelledby="nova-titulo">
          <div className="grid gap-2">
            <h1 id="nova-titulo" className="text-3xl font-semibold tracking-tight">
              {t("Palavra-passe nova")}
            </h1>
            <p className="text-muted-foreground">
              {t("Escolhe uma palavra-passe que não uses noutros sites.")}
            </p>
          </div>

          {reset.isError && apiError?.field !== "password" ? (
            <Alert variant="destructive">
              <AlertDescription>
                {apiError
                  ? tr(apiError.message)
                  : t(
                      "Não foi possível alterar a palavra-passe. Verifica a ligação e tenta novamente.",
                    )}
              </AlertDescription>
            </Alert>
          ) : null}

          <FormField
            id={ids.password}
            label={t("Palavra-passe nova")}
            help={t("Pelo menos 8 caracteres, com letras e números.")}
            error={errors.password}
          >
            {(control) => (
              <PasswordInput
                {...control}
                className="h-11"
                autoComplete="new-password"
                value={values.password}
                onChange={(event) => update("password", event.target.value)}
              />
            )}
          </FormField>

          <FormField
            id={ids.confirmation}
            label={t("Repetir a palavra-passe nova")}
            error={errors.confirmation}
          >
            {(control) => (
              <PasswordInput
                {...control}
                className="h-11"
                autoComplete="new-password"
                value={values.confirmation}
                onChange={(event) => update("confirmation", event.target.value)}
              />
            )}
          </FormField>

          <Button type="submit" size="lg" className="h-11 w-full" disabled={reset.isPending}>
            {reset.isPending ? (
              <LoaderCircle className="animate-spin" aria-hidden="true" />
            ) : (
              <KeyRound aria-hidden="true" />
            )}
            {reset.isPending ? t("A guardar…") : t("Guardar palavra-passe")}
          </Button>
        </form>
      </CardContent>
    </Card>
  )
}
