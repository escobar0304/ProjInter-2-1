"use client"

import { CircleAlert, LoaderCircle, LogIn, TriangleAlert } from "lucide-react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import { useState, type FormEvent } from "react"

import { FormField } from "@/components/auth/form-field"
import { PasswordInput } from "@/components/auth/password-input"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { useLogin, useLogout, useSession } from "@/hooks/use-session"
import { ApiError } from "@/lib/api"
import { LOGIN_ERROR_CODES, loginFormSchema, safeNextPath, type LoginFormValues } from "@/lib/auth"

type Feedback = { variant: "destructive" | "warning"; title: string; text: string }

const fieldIds = { email: "entrar-email", password: "entrar-palavra-passe" } as const

/** Mensagem para cada resposta de erro do login (US_B011). */
function feedbackFor(error: unknown): Feedback {
  if (!(error instanceof ApiError)) {
    return {
      variant: "destructive",
      title: "Não foi possível entrar",
      text: "Verifica a ligação à internet e tenta novamente.",
    }
  }
  switch (error.code) {
    case LOGIN_ERROR_CODES.invalidCredentials:
      // Mensagem genérica: não diz se o email existe.
      return {
        variant: "destructive",
        title: "Email ou palavra-passe incorretos",
        text: "Confirma os dados e tenta novamente.",
      }
    case LOGIN_ERROR_CODES.emailNotVerified:
      return {
        variant: "warning",
        title: "A tua conta ainda não está ativa",
        text: "Falta confirmares o teu email. Abre o link que te enviámos quando criaste a conta.",
      }
    case LOGIN_ERROR_CODES.consentPending:
      return {
        variant: "warning",
        title: "A tua conta ainda não está ativa",
        text: "Falta a autorização do teu encarregado de educação. Pedimos-lha por email quando criaste a conta.",
      }
    case LOGIN_ERROR_CODES.accountSuspended:
    case LOGIN_ERROR_CODES.accountDeactivated:
      return {
        variant: "destructive",
        title: "A tua conta não está ativa",
        text: `${error.message} Se achas que é um engano, fala com a escola.`,
      }
    case LOGIN_ERROR_CODES.tooManyAttempts:
      // Bloqueio temporário (RNF29): a API diz quanto tempo esperar.
      return { variant: "warning", title: "Demasiadas tentativas", text: error.message }
    default:
      return { variant: "destructive", title: "Não foi possível entrar", text: error.message }
  }
}

function validate(values: LoginFormValues) {
  const result = loginFormSchema.safeParse(values)
  const errors: Partial<Record<keyof LoginFormValues, string>> = {}
  if (!result.success) {
    for (const issue of result.error.issues) {
      const field = issue.path[0] as keyof LoginFormValues
      errors[field] ??= issue.message
    }
  }
  return errors
}

/** Formulário de início de sessão (UC07), segundo o protótipo da US_B001 (ecrãs 03 a 05). */
export function LoginForm() {
  const router = useRouter()
  const { user, status } = useSession()
  const loginMutation = useLogin()
  const logoutMutation = useLogout()
  const [values, setValues] = useState<LoginFormValues>({ email: "", password: "" })
  const [submitted, setSubmitted] = useState(false)
  const [feedback, setFeedback] = useState<Feedback | null>(null)

  const errors = submitted ? validate(values) : {}

  function update(field: keyof LoginFormValues, value: string) {
    setValues((current) => ({ ...current, [field]: value }))
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setSubmitted(true)
    setFeedback(null)

    const result = loginFormSchema.safeParse(values)
    if (!result.success) {
      const first = result.error.issues[0]?.path[0] as keyof LoginFormValues
      document.getElementById(fieldIds[first])?.focus()
      return
    }

    loginMutation.mutate(result.data, {
      onSuccess: () => {
        const next = safeNextPath(new URLSearchParams(window.location.search).get("proximo"))
        router.replace(next ?? "/")
      },
      onError: (error) => setFeedback(feedbackFor(error)),
    })
  }

  // Quem já tem sessão não precisa do formulário (exceto logo a seguir ao login, enquanto redireciona).
  if (status === "authenticated" && user && !loginMutation.isSuccess) {
    return (
      <Card>
        <CardContent className="grid gap-4">
          <h1 className="text-2xl font-semibold tracking-tight">Já tens sessão iniciada</h1>
          <p className="text-muted-foreground">Entraste como {user.name}.</p>
          <div className="flex flex-col gap-3 sm:flex-row">
            <Button asChild size="lg" className="h-11">
              <Link href="/">Ir para o início</Link>
            </Button>
            <Button
              size="lg"
              variant="outline"
              className="h-11"
              disabled={logoutMutation.isPending}
              onClick={() => logoutMutation.mutate()}
            >
              Sair
            </Button>
          </div>
        </CardContent>
      </Card>
    )
  }

  const pending = loginMutation.isPending || loginMutation.isSuccess

  return (
    <Card>
      <CardContent>
        <form
          noValidate
          onSubmit={handleSubmit}
          className="grid gap-5"
          aria-labelledby="entrar-titulo"
        >
          <div className="grid gap-2">
            <h1 id="entrar-titulo" className="text-3xl font-semibold tracking-tight">
              Entrar
            </h1>
            <p className="text-muted-foreground">Usa o email e a palavra-passe da tua conta.</p>
          </div>

          {feedback ? (
            <Alert variant={feedback.variant}>
              {feedback.variant === "warning" ? (
                <TriangleAlert aria-hidden="true" />
              ) : (
                <CircleAlert aria-hidden="true" />
              )}
              <AlertTitle>{feedback.title}</AlertTitle>
              <AlertDescription>{feedback.text}</AlertDescription>
            </Alert>
          ) : null}

          <FormField id={fieldIds.email} label="Email" error={errors.email}>
            {(control) => (
              <Input
                {...control}
                type="email"
                inputMode="email"
                className="h-11"
                autoComplete="username"
                value={values.email}
                onChange={(e) => update("email", e.target.value)}
              />
            )}
          </FormField>

          <FormField id={fieldIds.password} label="Palavra-passe" error={errors.password}>
            {(control) => (
              <PasswordInput
                {...control}
                className="h-11"
                autoComplete="current-password"
                value={values.password}
                onChange={(e) => update("password", e.target.value)}
              />
            )}
          </FormField>

          <Link
            href="/recuperar-palavra-passe"
            className="justify-self-end text-sm font-medium text-primary underline underline-offset-4"
          >
            Esqueceste-te da palavra-passe?
          </Link>

          <Button type="submit" size="lg" className="h-11 w-full" disabled={pending}>
            {pending ? (
              <LoaderCircle className="animate-spin" aria-hidden="true" />
            ) : (
              <LogIn aria-hidden="true" />
            )}
            {pending ? "A entrar…" : "Entrar"}
          </Button>

          <p className="text-center text-sm text-muted-foreground">
            Ainda não tens conta?{" "}
            <Link href="/registo" className="font-medium text-primary underline underline-offset-4">
              Criar conta
            </Link>
          </p>
        </form>
      </CardContent>
    </Card>
  )
}
