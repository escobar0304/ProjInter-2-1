"use client"

import { LayoutDashboard, LogIn, LogOut, Menu, UserRound } from "lucide-react"
import Link from "next/link"
import { usePathname, useRouter } from "next/navigation"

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
import { useLogout, useSession } from "@/hooks/use-session"
import { initials } from "@/lib/auth"
import { publicNav } from "@/lib/navigation"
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

  function handleLogout() {
    logout.mutate(undefined, { onSettled: () => router.push("/") })
  }

  const firstName = user?.name.split(/\s+/)[0] ?? ""

  return (
    <header className="sticky top-0 z-40 border-b bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/80">
      <div className="mx-auto flex h-16 max-w-6xl items-center gap-6 px-4">
        <SiteLogo />

        <nav aria-label="Navegação principal" className="hidden md:block">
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
                    {item.label}
                  </Link>
                </li>
              )
            })}
          </ul>
        </nav>

        {/* Ações da sessão (US_B006). Enquanto se pergunta à API, o espaço fica reservado. */}
        <div className="ml-auto hidden items-center gap-2 md:flex">
          {status === "loading" ? <div className="h-9 w-44" aria-hidden="true" /> : null}
          {status === "guest" ? (
            <>
              <Button variant="ghost" asChild>
                <Link href="/entrar">
                  <LogIn aria-hidden="true" />
                  Entrar
                </Link>
              </Button>
              <Button asChild>
                <Link href="/registo">Criar conta</Link>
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
                    Administração
                  </Link>
                </Button>
              ) : null}
              <Button variant="ghost" asChild className="gap-2 pl-1.5">
                <Link
                  href="/perfil"
                  aria-current={isActive(pathname, "/perfil") ? "page" : undefined}
                >
                  <Avatar name={user.name} />
                  {firstName}
                  <span className="sr-only">: o meu perfil</span>
                </Link>
              </Button>
              <Button variant="ghost" onClick={handleLogout} disabled={logout.isPending}>
                <LogOut aria-hidden="true" />
                Sair
              </Button>
            </>
          ) : null}
        </div>

        {/* Navegação em ecrãs pequenos (RNF01) */}
        <div className="ml-auto flex items-center gap-1 md:hidden">
          {status === "authenticated" && user ? (
            <Link
              href="/perfil"
              className="rounded-full focus-visible:ring-[3px] focus-visible:ring-ring/50 focus-visible:outline-none"
            >
              <Avatar name={user.name} />
              <span className="sr-only">O meu perfil</span>
            </Link>
          ) : null}
          <Sheet>
            <SheetTrigger asChild>
              <Button variant="ghost" size="icon">
                <Menu />
                <span className="sr-only">Abrir menu</span>
              </Button>
            </SheetTrigger>
            <SheetContent side="right" className="w-72">
              <SheetHeader>
                <SheetTitle>Menu</SheetTitle>
                <SheetDescription className="sr-only">Navegação principal</SheetDescription>
              </SheetHeader>
              <nav aria-label="Navegação principal" className="px-4">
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
                            {item.label}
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
                            Administração
                          </Link>
                        </Button>
                      </SheetClose>
                    ) : null}
                    <SheetClose asChild>
                      <Button variant="outline" asChild>
                        <Link href="/perfil">
                          <UserRound aria-hidden="true" />O meu perfil
                        </Link>
                      </Button>
                    </SheetClose>
                    <SheetClose asChild>
                      <Button variant="ghost" onClick={handleLogout} disabled={logout.isPending}>
                        <LogOut aria-hidden="true" />
                        Sair
                      </Button>
                    </SheetClose>
                  </>
                ) : (
                  <>
                    <SheetClose asChild>
                      <Button variant="outline" asChild>
                        <Link href="/entrar">Entrar</Link>
                      </Button>
                    </SheetClose>
                    <SheetClose asChild>
                      <Button asChild>
                        <Link href="/registo">Criar conta</Link>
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
