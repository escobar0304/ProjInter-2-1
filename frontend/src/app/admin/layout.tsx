import type { Metadata } from "next"

import { AdminShell } from "@/components/admin/admin-shell"
import { RequireManager } from "@/components/admin/require-manager"

export const metadata: Metadata = {
  title: { template: "%s · Administração", default: "Administração" },
}

/** Backoffice (US_C001): só para o Manager e o Administrator. */
export default function Layout({ children }: LayoutProps<"/admin">) {
  return (
    <RequireManager>
      <AdminShell>{children}</AdminShell>
    </RequireManager>
  )
}
