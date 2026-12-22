"use client"

import { useState } from "react"
import type { z } from "zod"

import { fieldErrors, formFieldFromApi } from "@/lib/admin"
import { ApiError } from "@/lib/api"
import { msg } from "@/lib/i18n"

/**
 * Estado de um formulário do backoffice: valores, erros por campo e mensagem final.
 *
 * `validate` confirma os valores com o schema zod e põe o foco no primeiro campo errado.
 * `fail` mostra o erro da API no campo indicado por ela (ex.: translations.pt.title).
 */
export function useAdminForm<S extends z.ZodObject>(
  schema: S,
  initial: z.infer<S>,
  idPrefix: string,
) {
  type Values = z.infer<S>
  const [values, setValues] = useState<Values>(initial)
  const [errors, setErrors] = useState<Record<string, string>>({})
  const [message, setMessage] = useState({ text: "", error: false })

  function set<K extends keyof Values & string>(field: K, value: Values[K]) {
    setValues((current) => ({ ...current, [field]: value }))
    setErrors((current) => ({ ...current, [field]: "" }))
    setMessage({ text: "", error: false })
  }

  function focus(field: string) {
    document.getElementById(`${idPrefix}-${field}`)?.focus()
  }

  function validate(): Values | null {
    const parsed = schema.safeParse(values)
    if (parsed.success) {
      setErrors({})
      return parsed.data as Values
    }
    const fields = fieldErrors(parsed.error)
    setErrors(fields)
    setMessage({ text: msg("Corrige os campos assinalados."), error: true })
    focus(Object.keys(fields)[0] ?? "")
    return null
  }

  function fail(error: unknown) {
    const field = error instanceof ApiError ? formFieldFromApi(error.field) : undefined
    if (error instanceof ApiError && field && field in values) {
      setErrors({ [field]: error.message })
      focus(field)
    }
    setMessage({
      text:
        error instanceof ApiError
          ? error.message
          : msg("Não foi possível guardar. Tenta novamente."),
      error: true,
    })
  }

  return {
    values,
    setValues,
    set,
    errors,
    message,
    setMessage,
    validate,
    fail,
    /** Atributos comuns de um campo: id, valor, alteração e erro. */
    field<K extends keyof Values & string>(name: K) {
      return {
        id: `${idPrefix}-${name}`,
        value: String(values[name] ?? ""),
        onChange: (value: string) => set(name, value as Values[K]),
        error: errors[name] || undefined,
      }
    },
  }
}
