"use client"

import { LayoutDashboard, LibraryBig, LogIn, LogOut, Menu, UserRound } from "lucide-react"
import Link from "next/link"
import { usePathname, useRouter } from "next/navigation"

import { LanguageSwitcher } from "@/components/layout/language-switcher"
import { SiteLogo } from "@/components/layout/site-logo"
import { Button } from "@/components/ui/button"
import {
  Sheet,
  SheetClose,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet"
import { useI18n } from "@/hooks/use-i18n"
import { useLogout, useSession } from "@/hooks/use-session"
import { initials } from "@/lib/auth"
import { myResourcesPath, publicNav } from "@/lib/navigation"
import { cn } from "@/lib/utils"

function isActive(pathname: string, href: string) {
  return href === "/" ? pathname === "/" : pathname.startsWith(href)
}

function Avatar({ name, className }: { name: string; className?: string }) {
  return (
    <span
      aria-hidden="true"
      className={cn(
        "flex size-8 shrink-0 items-center justify-center rounded-full bg-secondary text-xs font-medium text-secondary-foreground",
        className,
      )}
    >
      {initials(name)}
    </span>
  )
}

export function SiteHeader() {
  const pathname = usePathname()
  const router = useRouter()
  const { user, status, isManager } = useSession()
  const logout = useLogout()
  const { t } = useI18n()

  function handleLogout() {
    logout.mutate(undefined, { onSettled: () => router.push("/") })
  }

  const firstName = user?.name.split(/\s+/)[0] ?? ""

  return (
    <header className="sticky top-0 z-40 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/80">
      <div className="mx-auto flex h-16 max-w-6xl items-center gap-6 px-4">
        <SiteLogo />

        <nav aria-label={t("Navegação principal")} className="hidden lg:block">
          <ul className="flex items-center gap-1">
            {publicNav.map((item) => {
              const active = isActive(pathname, item.href)
              return (
                <li key={item.href}>
                  <Link
                    href={item.href}
                    aria-current={active ? "page" : undefined}
                    className={cn(
                      "rounded-md px-3 py-2 text-sm font-medium text-muted-foreground transition-colors hover:bg-accent hover:text-accent-foreground",
                      active && "text-foreground",
                    )}
                  >
                    {t(item.label)}
                  </Link>
                </li>
              )
            })}
          </ul>
        </nav>

        {/* Ações da sessão (US_B006). Enquanto se pergunta à API, o espaço fica reservado. */}
        <div className="ml-auto hidden items-center gap-2 lg:flex">
          <LanguageSwitcher className="mr-1" />
          {status === "loading" ? <div className="h-9 w-44" aria-hidden="true" /> : null}
          {status === "guest" ? (
            <>
              <Button variant="ghost" asChild>
                <Link href="/entrar">
                  <LogIn aria-hidden="true" />
                  {t("Entrar")}
                </Link>
              </Button>
              <Button asChild>
                <Link href="/registo">{t("Criar conta")}</Link>
              </Button>
            </>
          ) : null}
          {status === "authenticated" && user ? (
            <>
              {/* Backoffice (US_C001): só para o Manager e o Administrator. */}
              {isManager ? (
                <Button variant="ghost" asChild>
                  <Link
                    href="/admin"
                    aria-current={isActive(pathname, "/admin") ? "page" : undefined}
                  >
                    <LayoutDashboard aria-hidden="true" />
                    {t("Administração")}
                  </Link>
                </Button>
              ) : null}
              {/* Histórico (US_C009): o texto a partir de 1280 px e só o ícone abaixo disso. Com a
                  ligação da administração há menos espaço: só o ícone, a partir de 1280 px. */}
              <Button
                variant="ghost"
                asChild
                className={isManager ? "hidden xl:inline-flex" : undefined}
              >
                <Link
                  href={myResourcesPath}
                  aria-current={isActive(pathname, myResourcesPath) ? "page" : undefined}
                  title={t("Os meus recursos")}
                >
                  <LibraryBig aria-hidden="true" className={isManager ? undefined : "xl:hidden"} />
                  <span className={cn("sr-only", !isManager && "xl:not-sr-only")}>
                    {t("Os meus recursos")}
                  </span>
                </Link>
              </Button>
              <Button variant="ghost" asChild className="gap-2 pl-1.5">
                <Link
                  href="/perfil"
                  aria-current={isActive(pathname, "/perfil") ? "page" : undefined}
                >
                  <Avatar name={user.name} />
                  {firstName}
                  <span className="sr-only">{t(": o meu perfil")}</span>
                </Link>
              </Button>
              <Button variant="ghost" onClick={handleLogout} disabled={logout.isPending}>
                <LogOut aria-hidden="true" />
                {t("Sair")}
              </Button>
            </>
          ) : null}
        </div>

        {/* Navegação em ecrãs pequenos (RNF01) */}
        <div className="ml-auto flex items-center gap-1 lg:hidden">
          <LanguageSwitcher className="mr-1" />
          {status === "authenticated" && user ? (
            <Link
              href="/perfil"
              className="rounded-full focus-visible:ring-[3px] focus-visible:ring-ring/50 focus-visible:outline-none"
            >
              <Avatar name={user.name} />
              <span className="sr-only">{t("O meu perfil")}</span>
            </Link>
          ) : null}
          <Sheet>
            <SheetTrigger asChild>
              <Button variant="ghost" size="icon">
                <Menu />
                <span className="sr-only">{t("Abrir menu")}</span>
              </Button>
            </SheetTrigger>
            <SheetContent side="right" className="w-72">
              <SheetHeader>
                <SheetTitle>{t("Menu")}</SheetTitle>
                <SheetDescription className="sr-only">{t("Navegação principal")}</SheetDescription>
              </SheetHeader>
              <nav aria-label={t("Navegação principal")} className="px-4">
                <ul className="flex flex-col gap-1">
                  {publicNav.map((item) => {
                    const active = isActive(pathname, item.href)
                    return (
                      <li key={item.href}>
                        <SheetClose asChild>
                          <Link
                            href={item.href}
                            aria-current={active ? "page" : undefined}
                            className={cn(
                              "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium hover:bg-accent",
                              active && "bg-accent",
                            )}
                          >
                            <item.icon className="size-4" aria-hidden="true" />
                            {t(item.label)}
                          </Link>
                        </SheetClose>
                      </li>
                    )
                  })}
                </ul>
              </nav>
              <div className="mt-auto flex flex-col gap-2 p-4">
                {status === "authenticated" && user ? (
                  <>
                    <p className="flex items-center gap-2 px-1 pb-2 text-sm font-medium">
                      <Avatar name={user.name} />
                      {user.name}
                    </p>
                    {isManager ? (
                      <SheetClose asChild>
                        <Button variant="outline" asChild>
                          <Link href="/admin">
                            <LayoutDashboard aria-hidden="true" />
                            {t("Administração")}
                          </Link>
                        </Button>
                      </SheetClose>
                    ) : null}
                    <SheetClose asChild>
                      <Button variant="outline" asChild>
                        <Link href={myResourcesPath}>
                          <LibraryBig aria-hidden="true" />
                          {t("Os meus recursos")}
                        </Link>
                      </Button>
                    </SheetClose>
                    <SheetClose asChild>
                      <Button variant="outline" asChild>
                        <Link href="/perfil">
                          <UserRound aria-hidden="true" />
                          {t("O meu perfil")}
                        </Link>
                      </Button>
                    </SheetClose>
                    <SheetClose asChild>
                      <Button variant="ghost" onClick={handleLogout} disabled={logout.isPending}>
                        <LogOut aria-hidden="true" />
                        {t("Sair")}
                      </Button>
                    </SheetClose>
                  </>
                ) : (
                  <>
                    <SheetClose asChild>
                      <Button variant="outline" asChild>
                        <Link href="/entrar">{t("Entrar")}</Link>
                      </Button>
                    </SheetClose>
                    <SheetClose asChild>
                      <Button asChild>
                        <Link href="/registo">{t("Criar conta")}</Link>
                      </Button>
                    </SheetClose>
                  </>
                )}
              </div>
            </SheetContent>
          </Sheet>
        </div>
      </div>
    </header>
  )
}
