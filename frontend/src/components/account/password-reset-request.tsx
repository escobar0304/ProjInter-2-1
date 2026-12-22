"use client"

import { LoaderCircle, Mail } from "lucide-react"
import Link from "next/link"
import { useState, type FormEvent } from "react"

import { FormField } from "@/components/auth/form-field"
import { LinkResult } from "@/components/account/link-result"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { useRequestPasswordReset } from "@/hooks/use-account"
import { useI18n } from "@/hooks/use-i18n"
import { passwordResetRequestSchema } from "@/lib/account"
import { ApiError } from "@/lib/api"

const EMAIL_ID = "recuperar-email"

/**
 * Pedido de recuperação da palavra-passe (UC08, RF06). A resposta é sempre a mesma, exista
 * ou não uma conta com o email (RNF32): a página nunca diz se o email está registado.
 */
export function PasswordResetRequest() {
  const { t, tr } = useI18n()
  const request = useRequestPasswordReset()
  const [email, setEmail] = useState("")
  const [submitted, setSubmitted] = useState(false)

  const parsed = passwordResetRequestSchema.safeParse({ email })
  const error = submitted && !parsed.success ? parsed.error.issues[0]?.message : undefined

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitted(true)
    if (!parsed.success) {
      document.getElementById(EMAIL_ID)?.focus()
      return
    }
    request.mutate(parsed.data.email)
  }

  if (request.isSuccess) {
    return (
      <LinkResult
        tone="success"
        title={t("Vê o teu email")}
        actions={
          <Button asChild size="lg" variant="outline" className="h-11">
            <Link href="/entrar">{t("Voltar à página de entrada")}</Link>
          </Button>
        }
      >
        <p>{tr(request.data.message)}</p>
        <p>{t("Se não o encontrares, vê a pasta de spam.")}</p>
      </LinkResult>
    )
  }

  return (
    <Card>
      <CardContent>
        <form
          noValidate
          onSubmit={submit}
          className="grid gap-5"
          aria-labelledby="recuperar-titulo"
        >
          <div className="grid gap-2">
            <h1 id="recuperar-titulo" className="text-3xl font-semibold tracking-tight">
              {t("Recuperar a palavra-passe")}
            </h1>
            <p className="text-muted-foreground">
              {t(
                "Escreve o email da tua conta. Enviamos-te um link para escolheres uma palavra-passe nova.",
              )}
            </p>
          </div>

          {request.isError ? (
            <Alert variant="destructive">
              <AlertDescription>
                {request.error instanceof ApiError
                  ? tr(request.error.message)
                  : t("Não foi possível enviar o pedido. Verifica a ligação e tenta novamente.")}
              </AlertDescription>
            </Alert>
          ) : null}

          <FormField id={EMAIL_ID} label={t("Email")} error={error}>
            {(control) => (
              <Input
                {...control}
                type="email"
                inputMode="email"
                autoComplete="username"
                className="h-11"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
              />
            )}
          </FormField>

          <Button type="submit" size="lg" className="h-11 w-full" disabled={request.isPending}>
            {request.isPending ? (
              <LoaderCircle className="animate-spin" aria-hidden="true" />
            ) : (
              <Mail aria-hidden="true" />
            )}
            {request.isPending ? t("A enviar…") : t("Enviar link")}
          </Button>

          <p className="text-center text-sm text-muted-foreground">
            {t("Lembraste-te?")}{" "}
            <Link href="/entrar" className="font-medium text-primary underline underline-offset-4">
              {t("Entrar")}
            </Link>
          </p>
        </form>
      </CardContent>
    </Card>
  )
}
