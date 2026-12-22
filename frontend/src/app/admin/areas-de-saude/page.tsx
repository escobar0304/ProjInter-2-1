import type { Metadata } from "next"

import { DocumentTitle } from "@/components/layout/document-title"
import { HealthAreasAdmin } from "@/components/admin/health-areas-admin"

export const metadata: Metadata = { title: "Áreas de saúde" }

export default function Page() {
  return (
    <>
      <DocumentTitle title="Áreas de saúde" />
      <HealthAreasAdmin />
    </>
  )
}
