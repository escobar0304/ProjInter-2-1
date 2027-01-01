import { LOCALES, type Language } from "@/lib/i18n"

/**
 * Texto de um conteúdo no idioma pedido ou, se não houver tradução, em português (D08).
 * `lang` é o idioma do texto escolhido, para o atributo com o mesmo nome (leitores de ecrã).
 */
export function pick<T>(translations: { pt?: T; en?: T }, language: Language) {
  const found = translations[language] ? language : "pt"
  return { text: translations[found], lang: LOCALES[found], fallback: found !== language }
}
