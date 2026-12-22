import { en } from "@/lib/i18n/en"

/**
 * Interface em português e em inglês (US_C019, RNF05).
 *
 * O português é o texto de origem: cada frase escreve-se em português no próprio componente,
 * com t("…"), e a tradução inglesa fica em en.ts. O t() só aceita frases que existam em
 * en.ts, por isso uma frase sem tradução faz falhar o `npm run typecheck` (e o CI).
 *
 * Variáveis entre chavetas: t("Olá, {name}!", { name }).
 * Textos que chegam de fora (mensagens da API, erros do zod) passam por tr(), que traduz
 * quando conhece a frase e, se não, mostra-a como veio.
 */
export type Language = "pt" | "en"
export type MessageKey = keyof typeof en
export type Vars = Record<string, string | number>

export const LANGUAGES: { value: Language; label: string; short: string }[] = [
  { value: "pt", label: "Português", short: "PT" },
  { value: "en", label: "English", short: "EN" },
]

export const LOCALES: Record<Language, string> = { pt: "pt-PT", en: "en-GB" }

function fill(text: string, vars?: Vars) {
  if (!vars) return text
  return text.replace(/\{(\w+)\}/g, (match, name: string) =>
    name in vars ? String(vars[name]) : match,
  )
}

export function translate(language: Language, key: MessageKey, vars?: Vars): string {
  return fill(language === "en" ? en[key] : key, vars)
}

/** Frases com variáveis ("Pode ter até {max} caracteres."), para reconhecer textos já preenchidos. */
let patterns: { regex: RegExp; names: string[]; key: MessageKey }[] | null = null

function patternsFor() {
  patterns ??= (Object.keys(en) as MessageKey[])
    .filter((key) => key.includes("{"))
    .map((key) => {
      const names: string[] = []
      const source = key
        .split(/\{(\w+)\}/)
        .map((part, index) => {
          if (index % 2 === 0) return part.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")
          names.push(part)
          return "(.+?)"
        })
        .join("")
      return { regex: new RegExp(`^${source}$`), names, key }
    })
  return patterns
}

/**
 * Tradução de um texto qualquer (mensagens da API e do zod): devolve-o como veio se não houver
 * tradução. Reconhece também frases já preenchidas, como «Espera 5 minutos e tenta novamente.».
 */
export function translateLoose(language: Language, text: string, vars?: Vars): string {
  if (language === "pt") return fill(text, vars)
  if (text in en) return fill(en[text as MessageKey], vars)
  for (const { regex, names, key } of patternsFor()) {
    const match = regex.exec(text)
    if (!match) continue
    const found: Vars = {}
    names.forEach((name, index) => {
      found[name] = translateLoose(language, match[index + 1])
    })
    return fill(en[key], found)
  }
  return fill(text, vars)
}

/** Idioma do browser, para quem ainda não escolheu nenhum. */
export function browserLanguage(): Language {
  if (typeof navigator === "undefined") return "pt"
  const first = navigator.languages?.[0] ?? navigator.language ?? "pt"
  return first.toLowerCase().startsWith("en") ? "en" : "pt"
}

export type TFunction = (key: MessageKey, vars?: Vars) => string

/**
 * Marca um texto em português que só é traduzido mais tarde (ex.: mensagens do zod, que
 * aparecem através do FormField). Devolve o próprio texto, mas obriga a que exista em en.ts.
 */
export const msg = (key: MessageKey): MessageKey => key
