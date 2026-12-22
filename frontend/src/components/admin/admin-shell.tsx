"use client"

import {
  FolderTree,
  GraduationCap,
  HeartPulse,
  LayoutDashboard,
  type LucideIcon,
} from "lucide-react"
import Link from "next/link"
import { usePathname } from "next/navigation"
import type { ReactNode } from "react"

import { cn } from "@/lib/utils"

const adminNav: { href: string; label: string; icon: LucideIcon }[] = [
  { href: "/admin", label: "Início", icon: LayoutDashboard },
  { href: "/admin/recursos", label: "Recursos formativos", icon: GraduationCap },
  { href: "/admin/areas-de-saude", label: "Áreas de saúde", icon: HeartPulse },
  { href: "/admin/categorias", label: "Categorias", icon: FolderTree },
]

function isActive(pathname: string, href: string) {
  return href === "/admin" ? pathname === "/admin" : pathname.startsWith(href)
}

/** Moldura do backoffice: navegação própria e conteúdo. */
export function AdminShell({ children }: { children: ReactNode }) {
  const pathname = usePathname()
  return (
    <div className="mx-auto grid w-full max-w-6xl gap-6 px-4 py-8 md:grid-cols-[13rem_1fr] md:gap-10 md:py-12">
      <nav aria-label="Administração" className="min-w-0">
        <p className="mb-2 px-3 text-xs font-semibold tracking-wide text-muted-foreground uppercase">
          Administração
        </p>
        <ul className="flex gap-1 overflow-x-auto md:grid">
          {adminNav.map((item) => {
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
                  {item.label}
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
