"use client"

import { CircleAlert } from "lucide-react"
import type { ReactNode } from "react"

import { Label } from "@/components/ui/label"
import { useI18n } from "@/hooks/use-i18n"
import { cn } from "@/lib/utils"

/** Atributos que ligam o controlo à etiqueta, à ajuda e ao erro. */
export type FieldControlProps = {
  id: string
  "aria-invalid": true | undefined
  "aria-describedby": string | undefined
}

type FormFieldProps = {
  id: string
  /** Etiqueta do campo. Sem etiqueta, o próprio controlo tem de ter a sua (ex.: caixa de verificação). */
  label?: ReactNode
  /** Ajuda de preenchimento, junto ao campo. */
  help?: ReactNode
  /** Correção concreta, mostrada com o ícone de erro (guia de estilo). */
  error?: ReactNode
  className?: string
  children: (control: FieldControlProps) => ReactNode
}

/**
 * Campo de formulário acessível: a etiqueta está associada ao controlo e a ajuda
 * e o erro são anunciados através de aria-describedby (RNF04).
 */
export function FormField({ id, label, help, error, className, children }: FormFieldProps) {
  const helpId = `${id}-ajuda`
  const errorId = `${id}-erro`
  // As mensagens do zod e da API estão em português: traduzem-se aqui (US_C019).
  const { tr } = useI18n()
  const describedBy = [help ? helpId : null, error ? errorId : null].filter(Boolean).join(" ")

  return (
    <div className={cn("grid content-start gap-2", className)}>
      {label ? <Label htmlFor={id}>{label}</Label> : null}
      {children({
        id,
        "aria-invalid": error ? true : undefined,
        "aria-describedby": describedBy || undefined,
      })}
      {help ? (
        <p id={helpId} className="text-sm text-muted-foreground">
          {help}
        </p>
      ) : null}
      {error ? (
        <p id={errorId} className="flex items-start gap-1.5 text-sm text-destructive">
          <CircleAlert className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          <span>{typeof error === "string" ? tr(error) : error}</span>
        </p>
      ) : null}
    </div>
  )
}
