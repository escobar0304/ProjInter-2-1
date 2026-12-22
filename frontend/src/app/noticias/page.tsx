import type { Metadata } from "next"
import { Suspense } from "react"

import { DocumentTitle } from "@/components/layout/document-title"
import { Loading } from "@/components/layout/loading"
import { NewsView } from "@/components/library/news-view"

export const metadata: Metadata = { title: "Notícias" }

export default function Page() {
  return (
    <>
      <DocumentTitle title="Notícias" />
      <Suspense fallback={<Loading className="mx-auto w-full max-w-6xl px-4 py-12" />}>
        <NewsView />
      </Suspense>
    </>
  )
}
