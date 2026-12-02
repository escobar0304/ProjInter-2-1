import type { Metadata } from "next"
import { Suspense } from "react"

import { HealthAreasView } from "@/components/library/health-areas-view"

export const metadata: Metadata = { title: "Áreas de saúde" }

export default function Page() {
  return (
    <Suspense
      fallback={
        <p role="status" className="mx-auto w-full max-w-6xl px-4 py-12">
          A carregar…
        </p>
      }
    >
      <HealthAreasView />
    </Suspense>
  )
}
