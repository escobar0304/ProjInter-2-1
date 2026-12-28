import type { Metadata } from "next"

import { DocumentTitle } from "@/components/layout/document-title"
import { TrainingSearchView } from "@/components/training/training-search-view"

export const metadata: Metadata = { title: "Recursos formativos" }

export default function Page() {
  return (
    <>
      <DocumentTitle title="Recursos formativos" />
      <TrainingSearchView />
    </>
  )
}
