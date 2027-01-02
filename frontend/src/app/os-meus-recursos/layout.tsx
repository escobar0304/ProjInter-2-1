import { RequireSession } from "@/components/auth/require-session"

/** O histórico é reservado (RF12): sem sessão, redireciona para /entrar. */
export default function Layout({ children }: LayoutProps<"/os-meus-recursos">) {
  return <RequireSession>{children}</RequireSession>
}
