"use client"

import { ShieldAlert } from "lucide-react"
import Link from "next/link"
import type { ReactNode } from "react"

import { RequireSession } from "@/components/auth/require-session"
import { Button } from "@/components/ui/button"
import { useSession } from "@/hooks/use-session"

/**
 * Backoffice reservado ao Manager e ao Administrator (RF26, RF27).
 * É só uma ajuda à navegação: quem decide o acesso é a API, em cada pedido (RNF24).
 */
export function RequireManager({ children }: { children: ReactNode }) {
  return (
    <RequireSession>
      <ManagerOnly>{children}</ManagerOnly>
    </RequireSession>
  )
}

function ManagerOnly({ children }: { children: ReactNode }) {
  const { isManager } = useSession()
  if (isManager) return children
  return (
    <section className="mx-auto grid w-full max-w-3xl justify-items-start gap-4 px-4 py-12">
      <ShieldAlert className="size-8 text-destructive" aria-hidden="true" />
      <h1 className="text-2xl font-semibold">Sem acesso à administração</h1>
      <p className="text-muted-foreground">
        Esta área é só para os gestores de conteúdos e os administradores da plataforma.
      </p>
      <Button asChild>
        <Link href="/">Voltar ao início</Link>
      </Button>
    </section>
  )
}
