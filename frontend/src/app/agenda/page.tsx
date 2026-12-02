import type { Metadata } from "next"
import { Suspense } from "react"

import { ActivitiesView } from "@/components/library/activities-view"

export const metadata: Metadata = { title: "Agenda" }

export default function Page() {
  return (
    <Suspense
      fallback={
        <p role="status" className="mx-auto w-full max-w-6xl px-4 py-12">
          A carregar…
        </p>
      }
    >
      <ActivitiesView />
    </Suspense>
  )
}
