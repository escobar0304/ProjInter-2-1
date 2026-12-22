import type { Metadata } from "next"

import { DocumentTitle } from "@/components/layout/document-title"
import { CategoriesAdmin } from "@/components/admin/categories-admin"

export const metadata: Metadata = { title: "Categorias" }

export default function Page() {
  return (
    <>
      <DocumentTitle title="Categorias" />
      <CategoriesAdmin />
    </>
  )
}
