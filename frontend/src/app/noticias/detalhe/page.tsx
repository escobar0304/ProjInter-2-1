import type { Metadata } from "next"
import { Suspense } from "react"

import { DocumentTitle } from "@/components/layout/document-title"
import { Loading } from "@/components/layout/loading"
import { NewsDetailView } from "@/components/library/news-detail-view"

export const metadata: Metadata = { title: "Notícia" }

export default function Page() {
  return (
    <>
      <DocumentTitle title="Notícia" />
      <Suspense fallback={<Loading className="mx-auto w-full max-w-6xl px-4 py-12" />}>
        <NewsDetailView />
      </Suspense>
    </>
  )
}
