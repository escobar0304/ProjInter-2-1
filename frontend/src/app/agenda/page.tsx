import type { Metadata } from "next"
import { Suspense } from "react"

import { DocumentTitle } from "@/components/layout/document-title"
import { Loading } from "@/components/layout/loading"
import { ActivitiesView } from "@/components/library/activities-view"

export const metadata: Metadata = { title: "Agenda" }

export default function Page() {
  return (
    <>
      <DocumentTitle title="Agenda" />
      <Suspense fallback={<Loading className="mx-auto w-full max-w-6xl px-4 py-12" />}>
        <ActivitiesView />
      </Suspense>
    </>
  )
}
