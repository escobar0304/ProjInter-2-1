import type { Metadata } from "next"
import { Suspense } from "react"

import { NewsView } from "@/components/library/news-view"

export const metadata: Metadata = { title: "Notícias" }

export default function Page() {
  return (
    <Suspense
      fallback={
        <p role="status" className="mx-auto w-full max-w-6xl px-4 py-12">
          A carregar…
        </p>
      }
    >
      <NewsView />
    </Suspense>
  )
}
