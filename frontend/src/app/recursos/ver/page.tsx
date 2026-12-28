import type { Metadata } from "next"
import { Suspense } from "react"

import { DocumentTitle } from "@/components/layout/document-title"
import { Loading } from "@/components/layout/loading"
import { TrainingResourceView } from "@/components/training/training-resource-view"

export const metadata: Metadata = { title: "Recursos formativos" }

export default function Page() {
  return (
    <>
      <DocumentTitle title="Recursos formativos" />
      <Suspense fallback={<Loading className="mx-auto max-w-6xl px-4 py-12" />}>
        <TrainingResourceView />
      </Suspense>
    </>
  )
}
