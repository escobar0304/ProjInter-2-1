import type { Metadata } from "next"

import { DocumentTitle } from "@/components/layout/document-title"
import { PagePlaceholder } from "@/components/layout/page-placeholder"

export const metadata: Metadata = { title: "Recuperar a palavra-passe" }

export default function Page() {
  return (
    <>
      <DocumentTitle title="Recuperar a palavra-passe" />
      <PagePlaceholder
        title="Recuperar a palavra-passe"
        description="Pedido de um link por email para escolher uma nova palavra-passe (UC08)."
        userStory="US_C019"
      />
    </>
  )
}
