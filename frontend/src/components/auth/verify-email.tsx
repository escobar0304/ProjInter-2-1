"use client"

import {
  CircleAlert,
  CircleCheck,
  LoaderCircle,
  LogIn,
  RotateCw,
  TriangleAlert,
} from "lucide-react"
import Link from "next/link"
import { useSearchParams } from "next/navigation"
import { useEffect, useRef } from "react"

import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { useI18n } from "@/hooks/use-i18n"
import { useVerifyEmail } from "@/hooks/use-verify-email"
import { ApiError } from "@/lib/api"
import { cn } from "@/lib/utils"

type Outcome = "pending" | "active" | "pending_consent" | "invalid" | "error"

const icons = {
  pending: LoaderCircle,
  active: CircleCheck,
  pending_consent: TriangleAlert,
  invalid: CircleAlert,
  error: CircleAlert,
}

/**
 * Email Verification (UC04), o último passo do fluxo do registo: o link do email abre
 * /verificar-email?token=... e a página pede a verificação à API uma só vez.
 */
export function VerifyEmail() {
  const token = useSearchParams().get("token")
  const { mutate, data, error, status } = useVerifyEmail()
  const started = useRef(false)
  const titleRef = useRef<HTMLHeadingElement>(null)
  const { t, tr } = useI18n()

  useEffect(() => {
    // O token só pode ser usado uma vez. Em desenvolvimento, o StrictMode corre os efeitos
    // duas vezes; a ref mantém-se entre as duas e impede um segundo pedido.
    if (started.current || !token) return
    started.current = true
    mutate(token)
  }, [token, mutate])

  let outcome: Outcome = "pending"
  if (!token) outcome = "invalid"
  else if (status === "success") outcome = data.account_status
  else if (status === "error") {
    outcome = error instanceof ApiError && error.code === "invalid_token" ? "invalid" : "error"
  }

  const done = outcome !== "pending"
  useEffect(() => {
    // Com o resultado, o foco passa para o título, para o leitor de ecrã o anunciar.
    if (done) titleRef.current?.focus()
  }, [done])

  const Icon = icons[outcome]

  return (
    <Card>
      <CardContent className="grid gap-6">
        <span
          className={cn(
            "flex size-12 items-center justify-center rounded-full",
            outcome === "active" && "bg-success-surface text-success",
            outcome === "pending_consent" && "bg-warning-surface text-warning",
            (outcome === "invalid" || outcome === "error") &&
              "bg-destructive-surface text-destructive",
            outcome === "pending" && "bg-accent text-accent-foreground",
          )}
        >
          <Icon
            className={cn("size-6", outcome === "pending" && "animate-spin")}
            aria-hidden="true"
          />
        </span>

        <div className="grid gap-2">
          <h1
            ref={titleRef}
            tabIndex={-1}
            className="text-3xl font-semibold tracking-tight outline-none"
          >
            {t("Confirmar email")}
          </h1>
          <div role="status" className="text-muted-foreground">
            {outcome === "pending" ? <p>{t("A confirmar o teu email…")}</p> : null}
            {outcome === "active" ? <p>{t("Email confirmado. Já podes entrar.")}</p> : null}
            {outcome === "pending_consent" ? (
              <p>
                {t(
                  "Email confirmado. Falta a autorização do teu encarregado de educação: enviámos-lhe um pedido por email.",
                )}
              </p>
            ) : null}
            {outcome === "invalid" ? <p>{t("O link não é válido ou já expirou.")}</p> : null}
            {outcome === "error" ? (
              <p>
                {error instanceof ApiError
                  ? tr(error.message)
                  : t(
                      "Não foi possível confirmar o email. Verifica a ligação à internet e tenta novamente.",
                    )}
              </p>
            ) : null}
          </div>
        </div>

        {outcome === "active" ? (
          <Button asChild size="lg" className="h-11">
            <Link href="/entrar">
              <LogIn aria-hidden="true" />
              {t("Entrar")}
            </Link>
          </Button>
        ) : null}
        {outcome === "pending_consent" ? (
          <Button asChild size="lg" variant="outline" className="h-11">
            <Link href="/">{t("Voltar ao início")}</Link>
          </Button>
        ) : null}
        {outcome === "invalid" ? (
          <p className="text-sm text-muted-foreground">
            {t("Ainda não tens conta?")}{" "}
            <Link href="/registo" className="font-medium text-primary underline underline-offset-4">
              {t("Criar conta")}
            </Link>
          </p>
        ) : null}
        {outcome === "error" && token ? (
          <Button size="lg" variant="outline" className="h-11" onClick={() => mutate(token)}>
            <RotateCw aria-hidden="true" />
            {t("Tentar novamente")}
          </Button>
        ) : null}
      </CardContent>
    </Card>
  )
}
