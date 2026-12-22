import type { Metadata } from "next"
import { Suspense } from "react"

import { DocumentTitle } from "@/components/layout/document-title"
import { Loading } from "@/components/layout/loading"
import { ResourceEditor } from "@/components/admin/resource-editor"

export const metadata: Metadata = { title: "Recurso formativo" }

export default function Page() {
  return (
    <>
      <DocumentTitle title="Recurso formativo" />
      <Suspense fallback={<Loading />}>
        <ResourceEditor />
      </Suspense>
    </>
  )
}
