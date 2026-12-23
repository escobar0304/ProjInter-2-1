import type { Metadata } from "next"
import { Suspense } from "react"

import { DocumentTitle } from "@/components/layout/document-title"
import { Loading } from "@/components/layout/loading"
import { QuestionnairesAdmin } from "@/components/admin/questionnaires-admin"

export const metadata: Metadata = { title: "Questionários" }

export default function Page() {
  return (
    <>
      <DocumentTitle title="Questionários" />
      <Suspense fallback={<Loading />}>
        <QuestionnairesAdmin />
      </Suspense>
    </>
  )
}
