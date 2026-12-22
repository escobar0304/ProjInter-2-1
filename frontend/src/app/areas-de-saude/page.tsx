import type { Metadata } from "next"
import { Suspense } from "react"

import { DocumentTitle } from "@/components/layout/document-title"
import { Loading } from "@/components/layout/loading"
import { HealthAreasView } from "@/components/library/health-areas-view"

export const metadata: Metadata = { title: "Áreas de saúde" }

export default function Page() {
  return (
    <>
      <DocumentTitle title="Áreas de saúde" />
      <Suspense fallback={<Loading className="mx-auto w-full max-w-6xl px-4 py-12" />}>
        <HealthAreasView />
      </Suspense>
    </>
  )
}
