import { RequireSession } from "@/components/auth/require-session"

/** O perfil é reservado (RF12): sem sessão, redireciona para /entrar. */
export default function Layout({ children }: LayoutProps<"/perfil">) {
  return <RequireSession>{children}</RequireSession>
}
