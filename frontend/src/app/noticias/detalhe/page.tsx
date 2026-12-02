import type { Metadata } from "next"
import { Suspense } from "react"

import { NewsDetailView } from "@/components/library/news-detail-view"

export const metadata: Metadata = { title: "Notícia" }

export default function Page() {
  return (
    <Suspense
      fallback={
        <p role="status" className="mx-auto w-full max-w-6xl px-4 py-12">
          A carregar…
        </p>
      }
    >
      <NewsDetailView />
    </Suspense>
  )
}
