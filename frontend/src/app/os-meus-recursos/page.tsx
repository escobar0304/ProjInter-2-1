import type { Metadata } from "next"

import { MyResourcesView } from "@/components/history/my-resources-view"
import { DocumentTitle } from "@/components/layout/document-title"

export const metadata: Metadata = { title: "Os meus recursos" }

export default function Page() {
  return (
    <>
      <DocumentTitle title="Os meus recursos" />
      <MyResourcesView />
    </>
  )
}
