"use client"

import { LoaderCircle, ShieldOff } from "lucide-react"
import Link from "next/link"
import { useSearchParams } from "next/navigation"

import { ConfirmDialog } from "@/components/admin/confirm-dialog"
import { LinkResult, formatDateTime } from "@/components/account/link-result"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { useRevocation, useRevokeConsent } from "@/hooks/use-account"
import { useI18n } from "@/hooks/use-i18n"
import { CONSENT_ERROR_CODES, type ConsentDetails } from "@/lib/account"
import { ApiError } from "@/lib/api"

/**
 * Retirar a autorização (UC06, RF45): o link do email que o Guardian recebe depois de aceitar
 * abre /consentimento/revogar?token=... Retirar a autorização suspende a conta do Minor.
 * Quando o aluno faz 18 anos, o link deixa de funcionar (D12).
 */
export function ConsentRevocation() {
  const token = useSearchParams().get("token")
  const { t, tr } = useI18n()
  const revocation = useRevocation(token)

  const invalid =
    revocation.error instanceof ApiError &&
    revocation.error.code === CONSENT_ERROR_CODES.invalidToken
  if (!token || invalid) {
    return (
      <LinkResult tone="error" title={t("Link inválido")}>
        <p>{t("O link não é válido. Abre-o a partir do email que recebeste.")}</p>
      </LinkResult>
    )
  }
  if (revocation.isPending) {
    return (
      <LinkResult tone="loading" title={t("Retirar a autorização")}>
        <p>{t("A abrir a autorização…")}</p>
      </LinkResult>
    )
  }
  if (revocation.isError) {
    return (
      <LinkResult
        tone="error"
        title={t("Retirar a autorização")}
        actions={
          <Button size="lg" variant="outline" className="h-11" onClick={() => revocation.refetch()}>
            {t("Tentar novamente")}
          </Button>
        }
      >
        <p>
          {revocation.error instanceof ApiError
            ? tr(revocation.error.message)
            : t(
                "Não foi possível abrir a autorização. Verifica a ligação à internet e tenta novamente.",
              )}
        </p>
      </LinkResult>
    )
  }
  if (revocation.data.status === "accepted") {
    return <ActiveConsent token={token} details={revocation.data} />
  }
  return <RevocationOutcome details={revocation.data} />
}

function ActiveConsent({ token, details }: { token: string; details: ConsentDetails }) {
  const { t, tr, locale } = useI18n()
  const revoke = useRevokeConsent(token)
  const name = details.minor_name

  return (
    <LinkResult
      tone="info"
      title={t("Retirar a autorização")}
      actions={
        <ConfirmDialog
          title={t("Retirar a autorização?")}
          description={t(
            "A conta de {name} fica suspensa e deixa de poder entrar na plataforma. Esta ação não pode ser desfeita por este link.",
            { name },
          )}
          confirmLabel={t("Retirar autorização")}
          onConfirm={() => revoke.mutate()}
          trigger={
            <Button size="lg" variant="destructive" className="h-11" disabled={revoke.isPending}>
              {revoke.isPending ? (
                <LoaderCircle className="animate-spin" aria-hidden="true" />
              ) : (
                <ShieldOff aria-hidden="true" />
              )}
              {t("Retirar autorização")}
            </Button>
          }
        />
      }
    >
      <p>
        {t("Autorizou a conta de {name} em {date}.", {
          name,
          date: formatDateTime(details.decided_at ?? details.requested_at, locale),
        })}
      </p>
      <p>
        {t(
          "Se retirar a autorização, a conta fica suspensa. Para a voltar a ativar, fale com a escola.",
        )}
      </p>
      {revoke.isError ? (
        <Alert variant="destructive">
          <AlertDescription>
            {revoke.error instanceof ApiError
              ? tr(revoke.error.message)
              : t("Não foi possível retirar a autorização. Tenta novamente.")}
          </AlertDescription>
        </Alert>
      ) : null}
    </LinkResult>
  )
}

function RevocationOutcome({ details }: { details: ConsentDetails }) {
  const { t, locale } = useI18n()
  const name = details.minor_name
  const home = (
    <Button asChild size="lg" variant="outline" className="h-11">
      <Link href="/">{t("Conhecer a plataforma")}</Link>
    </Button>
  )

  if (details.status === "revoked") {
    return (
      <LinkResult tone="success" title={t("Autorização retirada")} actions={home}>
        <p>
          {t("Retirou a autorização em {date}. A conta de {name} está suspensa.", {
            date: formatDateTime(details.revoked_at ?? details.requested_at, locale),
            name,
          })}
        </p>
      </LinkResult>
    )
  }
  if (details.status === "expired") {
    return (
      <LinkResult tone="info" title={t("A autorização já não é precisa")} actions={home}>
        <p>
          {t("{name} já fez 18 anos: a conta deixou de depender da sua autorização.", { name })}
        </p>
      </LinkResult>
    )
  }
  return (
    <LinkResult tone="warning" title={t("Autorização inativa")} actions={home}>
      <p>{t("Esta autorização já não está ativa.")}</p>
    </LinkResult>
  )
}
