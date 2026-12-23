"use client"

import { FolderTree, GraduationCap, HeartPulse, type LucideIcon, Users } from "lucide-react"
import Link from "next/link"

import { AdminHeading } from "@/components/admin/admin-shell"
import { Card, CardContent, CardHeader } from "@/components/ui/card"
import {
  useAccounts,
  useAdminCategories,
  useAdminHealthAreas,
  useAdminResources,
} from "@/hooks/use-admin"
import { useI18n } from "@/hooks/use-i18n"
import { useSession } from "@/hooks/use-session"

const noFilters = {}

/** Entrada do backoffice: um atalho por tipo de conteúdo (e, para o Administrator, as
 * contas), com os totais. */
export function AdminHome() {
  const { user, isAdministrator } = useSession()
  const { t } = useI18n()
  const accounts = useAccounts(noFilters, isAdministrator)
  const areas = useAdminHealthAreas()
  const categories = useAdminCategories()
  const resources = useAdminResources(noFilters)

  const count = (data: { status: string }[] | undefined) => {
    if (!data) return "…"
    const published = data.filter((item) => item.status === "published").length
    return t("{total} no total, {published} publicados", { total: data.length, published })
  }

  const sections: { href: string; title: string; text: string; total: string; icon: LucideIcon }[] =
    [
      {
        href: "/admin/recursos",
        title: t("Recursos formativos"),
        text: t("Workshops e webinars, com os níveis e os materiais de apoio."),
        total: count(resources.data),
        icon: GraduationCap,
      },
      {
        href: "/admin/areas-de-saude",
        title: t("Áreas de saúde"),
        text: t("Os temas que organizam os recursos e a biblioteca."),
        total: count(areas.data),
        icon: HeartPulse,
      },
      {
        href: "/admin/categorias",
        title: t("Categorias"),
        text: t("Os tipos de publicação da biblioteca virtual."),
        total: count(categories.data),
        icon: FolderTree,
      },
      ...(isAdministrator
        ? [
            {
              href: "/admin/utilizadores",
              title: t("Utilizadores"),
              text: t("As contas da plataforma: perfil de acesso, estado e data de nascimento."),
              total: accounts.data ? t("{count} contas", { count: accounts.data.total }) : "…",
              icon: Users,
            },
          ]
        : []),
    ]

  return (
    <>
      <AdminHeading
        title={t("Administração")}
        description={t("Olá, {name}. O que queres gerir hoje?", {
          name: user?.name.split(/\s+/)[0] ?? "",
        })}
      />
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {sections.map((section) => (
          <li key={section.href}>
            <Link
              href={section.href}
              className="block h-full rounded-xl focus-visible:ring-[3px] focus-visible:ring-ring/50 focus-visible:outline-none"
            >
              <Card className="h-full transition-colors hover:bg-accent/50">
                <CardHeader>
                  <section.icon className="mb-2 size-7 text-primary" aria-hidden="true" />
                  <h2 className="text-lg font-semibold">{section.title}</h2>
                </CardHeader>
                <CardContent className="grid gap-2">
                  <p className="text-sm text-muted-foreground">{section.text}</p>
                  <p className="text-sm font-medium">{section.total}</p>
                </CardContent>
              </Card>
            </Link>
          </li>
        ))}
      </ul>
    </>
  )
}
