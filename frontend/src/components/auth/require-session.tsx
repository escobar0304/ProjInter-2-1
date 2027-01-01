"use client"

import { LoaderCircle } from "lucide-react"
import { usePathname, useRouter } from "next/navigation"
import { useEffect, useRef, type ReactNode } from "react"

import { useI18n } from "@/hooks/use-i18n"
import { useSession } from "@/hooks/use-session"

/**
 * Rota reservada (RF12): sem sessão, redireciona para /entrar e volta depois do login.
 * Se a sessão terminar nesta página (ex.: «Sair»), vai para o início.
 * É só uma ajuda à navegação; quem decide o acesso é a API, em cada pedido (RNF24).
 */
export function RequireSession({ children }: { children: ReactNode }) {
  const { status } = useSession()
  const { t } = useI18n()
  const router = useRouter()
  const pathname = usePathname()
  const hadSession = useRef(false)

  useEffect(() => {
    if (status === "authenticated") hadSession.current = true
    if (status !== "guest") return
    // Com os parâmetros do endereço (ex.: ?id=), para voltar ao mesmo questionário (US_C004).
    const next = pathname + window.location.search
    router.replace(hadSession.current ? "/" : `/entrar?proximo=${encodeURIComponent(next)}`)
  }, [status, router, pathname])

  if (status !== "authenticated") {
    return (
      <div
        role="status"
        className="mx-auto flex w-full max-w-6xl items-center gap-2 px-4 py-12 text-muted-foreground"
      >
        <LoaderCircle className="size-4 animate-spin" aria-hidden="true" />
        {status === "loading" ? t("A verificar a sessão…") : t("A abrir a página de entrada…")}
      </div>
    )
  }

  return children
}
