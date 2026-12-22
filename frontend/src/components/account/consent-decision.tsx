"use client"

import { Check, LoaderCircle, X } from "lucide-react"
import Link from "next/link"
import { useSearchParams } from "next/navigation"

import { ConfirmDialog } from "@/components/admin/confirm-dialog"
import { LinkResult, formatDateTime } from "@/components/account/link-result"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { useConsent, useDecideConsent } from "@/hooks/use-account"
import { useI18n } from "@/hooks/use-i18n"
import { CONSENT_ERROR_CODES, type ConsentDetails } from "@/lib/account"
import { ApiError } from "@/lib/api"

/**
 * Consentimento parental (UC05, RF04): o link do email do Guardian abre
 * /consentimento?token=... O Guardian lê o pedido e o texto legal e aceita ou recusa,
 * uma só vez. O Guardian não tem conta (D11): o link é a sua identificação.
 */
export function ConsentDecision() {
  const token = useSearchParams().get("token")
  const { t, tr } = useI18n()
  const consent = useConsent(token)

  if (!token || isInvalid(consent.error)) {
    return (
      <LinkResult tone="error" title={t("Link inválido")}>
        <p>{t("O link não é válido. Abre-o a partir do email que recebeste.")}</p>
      </LinkResult>
    )
  }
  if (consent.isPending) {
    return (
      <LinkResult tone="loading" title={t("Autorização parental")}>
        <p>{t("A abrir o pedido…")}</p>
      </LinkResult>
    )
  }
  if (consent.isError) {
    return (
      <LinkResult
        tone="error"
        title={t("Autorização parental")}
        actions={
          <Button size="lg" variant="outline" className="h-11" onClick={() => consent.refetch()}>
            {t("Tentar novamente")}
          </Button>
        }
      >
        <p>
          {consent.error instanceof ApiError
            ? tr(consent.error.message)
            : t(
                "Não foi possível abrir o pedido. Verifica a ligação à internet e tenta novamente.",
              )}
        </p>
      </LinkResult>
    )
  }
  if (consent.data.status === "pending") {
    return <PendingConsent token={token} details={consent.data} />
  }
  return <ConsentOutcome details={consent.data} />
}

function isInvalid(error: unknown) {
  return error instanceof ApiError && error.code === CONSENT_ERROR_CODES.invalidToken
}

function PendingConsent({ token, details }: { token: string; details: ConsentDetails }) {
  const { t, tr, locale } = useI18n()
  const decide = useDecideConsent(token)
  const pendingDecision = decide.isPending ? decide.variables : null

  return (
    <Card>
      <CardContent className="grid gap-6">
        <div className="grid gap-2">
          <h1 className="text-3xl font-semibold tracking-tight">{t("Autorização parental")}</h1>
          <p className="text-muted-foreground">
            {t(
              "{name} criou uma conta na plataforma Literacia em Saúde e indicou este email ({email}) como encarregado de educação.",
              { name: details.minor_name, email: details.guardian_email },
            )}
          </p>
          <p className="text-muted-foreground">
            {t(
              "Como tem menos de 18 anos, a conta só fica ativa com a sua autorização. O pedido é válido até {date}.",
              { date: formatDateTime(details.expires_at, locale) },
            )}
          </p>
        </div>

        <section aria-labelledby="consentimento-documento" className="grid gap-2">
          <h2 id="consentimento-documento" className="font-semibold">
            {t("Termos da autorização")}
          </h2>
          <div
            lang={details.language}
            tabIndex={0}
            className="max-h-72 overflow-y-auto rounded-lg border bg-muted/40 p-4 text-sm leading-relaxed whitespace-pre-line focus-visible:ring-[3px] focus-visible:ring-ring/50 focus-visible:outline-none"
          >
            {details.document}
          </div>
          <p className="text-xs text-muted-foreground">
            {t("Versão {version}", { version: details.document_version })}
          </p>
        </section>

        {decide.isError ? (
          <Alert variant="destructive">
            <AlertDescription>
              {decide.error instanceof ApiError
                ? tr(decide.error.message)
                : t("Não foi possível enviar a resposta. Tenta novamente.")}
            </AlertDescription>
          </Alert>
        ) : null}

        <p className="text-sm text-muted-foreground">
          {t(
            "Se aceitar, enviamos-lhe um email com um link para retirar a autorização quando quiser.",
          )}
        </p>
        <div className="flex flex-col gap-3 sm:flex-row">
          <Button
            size="lg"
            className="h-11"
            disabled={decide.isPending}
            onClick={() => decide.mutate("accept")}
          >
            {pendingDecision === "accept" ? (
              <LoaderCircle className="animate-spin" aria-hidden="true" />
            ) : (
              <Check aria-hidden="true" />
            )}
            {t("Aceitar e ativar a conta")}
          </Button>
          <ConfirmDialog
            title={t("Recusar o pedido?")}
            description={t(
              "A conta de {name} não vai ser ativada. Esta resposta não pode ser alterada.",
              { name: details.minor_name },
            )}
            confirmLabel={t("Recusar")}
            onConfirm={() => decide.mutate("refuse")}
            trigger={
              <Button size="lg" variant="outline" className="h-11" disabled={decide.isPending}>
                {pendingDecision === "refuse" ? (
                  <LoaderCircle className="animate-spin" aria-hidden="true" />
                ) : (
                  <X aria-hidden="true" />
                )}
                {t("Recusar")}
              </Button>
            }
          />
        </div>
      </CardContent>
    </Card>
  )
}

function ConsentOutcome({ details }: { details: ConsentDetails }) {
  const { t, locale } = useI18n()
  const name = details.minor_name
  const home = (
    <Button asChild size="lg" variant="outline" className="h-11">
      <Link href="/">{t("Conhecer a plataforma")}</Link>
    </Button>
  )

  switch (details.status) {
    case "accepted":
      return (
        <LinkResult tone="success" title={t("Autorização dada")} actions={home}>
          <p>{t("A conta de {name} está ativa. Obrigado!", { name })}</p>
          <p>
            {t("Enviámos-lhe um email com o link para retirar a autorização, se mudar de ideias.")}
          </p>
        </LinkResult>
      )
    case "refused":
      return (
        <LinkResult tone="info" title={t("Pedido recusado")} actions={home}>
          <p>{t("A conta de {name} não vai ser ativada.", { name })}</p>
        </LinkResult>
      )
    case "revoked":
      return (
        <LinkResult tone="info" title={t("Autorização retirada")} actions={home}>
          <p>
            {t("Retirou a autorização em {date}. A conta de {name} está suspensa.", {
              date: formatDateTime(details.revoked_at ?? details.requested_at, locale),
              name,
            })}
          </p>
        </LinkResult>
      )
    default:
      return (
        <LinkResult tone="warning" title={t("Pedido expirado")} actions={home}>
          <p>
            {t(
              "Este pedido já não pode ser respondido: passou o prazo de 7 dias ou {name} já fez 18 anos.",
              { name },
            )}
          </p>
        </LinkResult>
      )
  }
}
