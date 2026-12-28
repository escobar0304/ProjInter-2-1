import {
  BookOpen,
  CalendarDays,
  GraduationCap,
  HeartPulse,
  House,
  type LucideIcon,
} from "lucide-react"

import type { MessageKey } from "@/lib/i18n"

export type NavItem = {
  href: string
  /** Texto em português; traduz-se com t() (US_C019). */
  label: MessageKey
  icon: LucideIcon
}

/** Páginas públicas do frontoffice, acessíveis ao Guest (US_B007). */
export const publicNav: NavItem[] = [
  { href: "/", label: "Início", icon: House },
  { href: "/areas-de-saude", label: "Áreas de saúde", icon: HeartPulse },
  { href: "/noticias", label: "Notícias", icon: BookOpen },
  { href: "/agenda", label: "Agenda", icon: CalendarDays },
  { href: "/recursos", label: "Formação", icon: GraduationCap },
]
