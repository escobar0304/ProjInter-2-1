"use client"

import type { ReactNode } from "react"

import { FormField } from "@/components/auth/form-field"
import { Input } from "@/components/ui/input"
import { NativeSelect } from "@/components/ui/native-select"
import { Textarea } from "@/components/ui/textarea"

/**
 * Campos dos formulários do backoffice, sobre o FormField acessível da Sprint B:
 * etiqueta, ajuda e erro ligados ao controlo (RNF04).
 */
type BaseProps = {
  id: string
  label: string
  value: string
  onChange: (value: string) => void
  error?: string
  help?: ReactNode
  className?: string
}

export function TextField({
  type = "text",
  ...props
}: BaseProps & { type?: "text" | "url"; placeholder?: string }) {
  return (
    <FormField
      id={props.id}
      label={props.label}
      error={props.error}
      help={props.help}
      className={props.className}
    >
      {(control) => (
        <Input
          {...control}
          type={type}
          className="h-10"
          placeholder={props.placeholder}
          value={props.value}
          onChange={(event) => props.onChange(event.target.value)}
        />
      )}
    </FormField>
  )
}

export function TextAreaField(props: BaseProps) {
  return (
    <FormField
      id={props.id}
      label={props.label}
      error={props.error}
      help={props.help}
      className={props.className}
    >
      {(control) => (
        <Textarea
          {...control}
          rows={3}
          value={props.value}
          onChange={(event) => props.onChange(event.target.value)}
        />
      )}
    </FormField>
  )
}

export function SelectField({
  options,
  ...props
}: BaseProps & { options: readonly { value: string; label: string }[] }) {
  return (
    <FormField
      id={props.id}
      label={props.label}
      error={props.error}
      help={props.help}
      className={props.className}
    >
      {(control) => (
        <NativeSelect
          {...control}
          className="h-10"
          value={props.value}
          onChange={(event) => props.onChange(event.target.value)}
        >
          {options.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </NativeSelect>
      )}
    </FormField>
  )
}

/** Grupo de campos de um idioma (Português, obrigatório; English, opcional). */
export function LanguageGroup({
  language,
  children,
}: {
  language: "pt" | "en"
  children: ReactNode
}) {
  return (
    <fieldset className="grid min-w-0 gap-4 rounded-lg border p-4">
      <legend className="px-1 text-sm font-semibold">
        {language === "pt" ? "Português (obrigatório)" : "English (opcional)"}
      </legend>
      {children}
    </fieldset>
  )
}

/** Mensagem do resultado de uma ação, anunciada aos leitores de ecrã. */
export function Feedback({ message, error }: { message: string; error?: boolean }) {
  if (!message) return null
  return (
    <p
      role={error ? "alert" : "status"}
      className={error ? "text-sm text-destructive" : "text-sm text-success"}
    >
      {message}
    </p>
  )
}
