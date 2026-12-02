import { BookOpen, CalendarDays, HeartPulse, House, type LucideIcon } from "lucide-react"

export type NavItem = {
  href: string
  label: string
  icon: LucideIcon
}

/** Páginas públicas do frontoffice, acessíveis ao Guest (US_B007). */
export const publicNav: NavItem[] = [
  { href: "/", label: "Início", icon: House },
  { href: "/areas-de-saude", label: "Áreas de saúde", icon: HeartPulse },
  { href: "/noticias", label: "Notícias", icon: BookOpen },
  { href: "/agenda", label: "Agenda", icon: CalendarDays },
]
