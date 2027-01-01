import { RequireSession } from "@/components/auth/require-session"

/** Os questionários são só para quem tem sessão (RF12): sem ela, redireciona para /entrar. */
export default function Layout({ children }: LayoutProps<"/questionarios">) {
  return <RequireSession>{children}</RequireSession>
}
