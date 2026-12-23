import type { Metadata } from "next"

import { DocumentTitle } from "@/components/layout/document-title"
import { AdministratorOnly } from "@/components/admin/require-manager"
import { UsersAdmin } from "@/components/admin/users-admin"

export const metadata: Metadata = { title: "Utilizadores" }

export default function Page() {
  return (
    <>
      <DocumentTitle title="Utilizadores" />
      <AdministratorOnly>
        <UsersAdmin />
      </AdministratorOnly>
    </>
  )
}
