import type { ReactNode } from "react"

import { Button } from "@/components/ui/button"

export function LibrarySection({
  title,
  description,
  children,
}: {
  title: string
  description?: string
  children: ReactNode
}) {
  return (
    <section className="mx-auto w-full max-w-6xl px-4 py-10 sm:py-14">
      <h1 className="max-w-3xl text-3xl font-semibold tracking-tight sm:text-4xl">{title}</h1>
      {description && <p className="mt-3 max-w-2xl text-lg text-muted-foreground">{description}</p>}
      <p className="mt-3 text-sm text-muted-foreground">Conteúdos de demonstração.</p>
      <div className="mt-8">{children}</div>
    </section>
  )
}

export function LibraryFeedback({
  isPending,
  isError,
  onRetry,
}: {
  isPending: boolean
  isError: boolean
  onRetry: () => void
}) {
  if (isPending) return <p role="status">A carregar a biblioteca…</p>
  if (isError)
    return (
      <div role="alert" className="space-y-4">
        <p>Não foi possível carregar os conteúdos.</p>
        <Button onClick={onRetry}>Tentar novamente</Button>
      </div>
    )
  return null
}
