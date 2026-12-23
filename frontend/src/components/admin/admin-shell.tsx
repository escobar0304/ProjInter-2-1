"use client"

import {
  FolderTree,
  GraduationCap,
  HeartPulse,
  LayoutDashboard,
  type LucideIcon,
  Users,
} from "lucide-react"
import Link from "next/link"
import { usePathname } from "next/navigation"
import type { ReactNode } from "react"

import { useI18n } from "@/hooks/use-i18n"
import { useSession } from "@/hooks/use-session"
import type { MessageKey } from "@/lib/i18n"
import { cn } from "@/lib/utils"

type NavItem = { href: string; label: MessageKey; icon: LucideIcon }

const adminNav: NavItem[] = [
  { href: "/admin", label: "Início", icon: LayoutDashboard },
  { href: "/admin/recursos", label: "Recursos formativos", icon: GraduationCap },
  { href: "/admin/areas-de-saude", label: "Áreas de saúde", icon: HeartPulse },
  { href: "/admin/categorias", label: "Categorias", icon: FolderTree },
]

/** Só o Administrator gere as contas (US_C011). */
const administratorNav: NavItem[] = [
  { href: "/admin/utilizadores", label: "Utilizadores", icon: Users },
]

function isActive(pathname: string, href: string) {
  return href === "/admin" ? pathname === "/admin" : pathname.startsWith(href)
}

/** Moldura do backoffice: navegação própria e conteúdo. */
export function AdminShell({ children }: { children: ReactNode }) {
  const pathname = usePathname()
  const { t } = useI18n()
  const { isAdministrator } = useSession()
  const items = isAdministrator ? [...adminNav, ...administratorNav] : adminNav
  return (
    <div className="mx-auto grid w-full max-w-6xl gap-6 px-4 py-8 md:grid-cols-[13rem_1fr] md:gap-10 md:py-12">
      <nav aria-label={t("Administração")} className="min-w-0">
        <p className="mb-2 px-3 text-xs font-semibold tracking-wide text-muted-foreground uppercase">
          {t("Administração")}
        </p>
        <ul className="flex gap-1 overflow-x-auto md:grid">
          {items.map((item) => {
            const active = isActive(pathname, item.href)
            return (
              <li key={item.href} className="shrink-0">
                <Link
                  href={item.href}
                  aria-current={active ? "page" : undefined}
                  className={cn(
                    "flex items-center gap-2 rounded-md px-3 py-2 text-sm font-medium text-muted-foreground hover:bg-accent hover:text-accent-foreground",
                    active && "bg-accent text-accent-foreground",
                  )}
                >
                  <item.icon className="size-4" aria-hidden="true" />
                  {t(item.label)}
                </Link>
              </li>
            )
          })}
        </ul>
      </nav>
      <div className="min-w-0">{children}</div>
    </div>
  )
}

/** Título de cada página do backoffice, com a ação principal à direita. */
export function AdminHeading({
  title,
  description,
  action,
}: {
  title: string
  description?: string
  action?: ReactNode
}) {
  // O título e a descrição chegam já traduzidos (alguns têm o nome de um conteúdo).
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">{title}</h1>
        {description ? <p className="mt-2 text-muted-foreground">{description}</p> : null}
      </div>
      {action}
    </div>
  )
}
