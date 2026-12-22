"use client"

import { useQueryClient } from "@tanstack/react-query"
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react"

import { SESSION_QUERY_KEY, useSession } from "@/hooks/use-session"
import type { SessionUser } from "@/lib/auth"
import {
  LOCALES,
  browserLanguage,
  translate,
  translateLoose,
  type Language,
  type MessageKey,
  type Vars,
} from "@/lib/i18n"
import { updateLanguage } from "@/lib/profile"

const STORAGE_KEY = "idioma"

type I18n = {
  language: Language
  /** Locale para datas e números (pt-PT ou en-GB). */
  locale: string
  /** Muda o idioma. Com sessão, também o guarda no perfil (preferred_language). */
  setLanguage: (language: Language) => Promise<void>
  t: (key: MessageKey, vars?: Vars) => string
  tr: (text: string, vars?: Vars) => string
}

const I18nContext = createContext<I18n | null>(null)

function storedLanguage(): Language | null {
  try {
    const value = window.localStorage.getItem(STORAGE_KEY)
    return value === "pt" || value === "en" ? value : null
  } catch {
    return null
  }
}

/**
 * Idioma da interface: com sessão, o do perfil; sem sessão, o escolhido neste browser ou,
 * se nunca foi escolhido, o do browser. O primeiro render é sempre em português (é o do
 * export estático) e muda logo a seguir, no browser.
 */
export function I18nProvider({ children }: { children: ReactNode }) {
  const { user } = useSession()
  const queryClient = useQueryClient()
  const [choice, setChoice] = useState<Language | null>(null)

  useEffect(() => {
    // Só no browser: o localStorage e o idioma do browser não existem no export estático.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setChoice(storedLanguage() ?? browserLanguage())
  }, [])

  const language: Language = user?.preferred_language ?? choice ?? "pt"

  useEffect(() => {
    // O idioma do perfil passa a ser também o deste browser, para continuar depois de sair.
    if (!user) return
    try {
      window.localStorage.setItem(STORAGE_KEY, user.preferred_language)
    } catch {
      // Sem localStorage: a escolha não fica guardada.
    }
    // eslint-disable-next-line react-hooks/set-state-in-effect
    setChoice(user.preferred_language)
  }, [user])

  useEffect(() => {
    document.documentElement.lang = LOCALES[language]
  }, [language])

  const setLanguage = useCallback(
    async (next: Language) => {
      setChoice(next)
      try {
        window.localStorage.setItem(STORAGE_KEY, next)
      } catch {
        // Sem localStorage (modo privado): a escolha vale só até fechar a página.
      }
      if (user && user.preferred_language !== next) {
        const profile = await updateLanguage(next)
        queryClient.setQueryData<SessionUser | null>(SESSION_QUERY_KEY, (current) =>
          current ? { ...current, preferred_language: profile.preferred_language } : current,
        )
        queryClient.invalidateQueries({ queryKey: ["profile"] })
      }
    },
    [user, queryClient],
  )

  const value = useMemo<I18n>(
    () => ({
      language,
      locale: LOCALES[language],
      setLanguage,
      t: (key, vars) => translate(language, key, vars),
      tr: (text, vars) => translateLoose(language, text, vars),
    }),
    [language, setLanguage],
  )

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>
}

/**
 * Textos no idioma da interface.
 *
 * @example
 * const { t } = useI18n()
 * return <h1>{t("O meu perfil")}</h1>
 */
export function useI18n(): I18n {
  const context = useContext(I18nContext)
  if (!context) throw new Error("useI18n tem de ser usado dentro do I18nProvider.")
  return context
}
