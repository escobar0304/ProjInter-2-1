import type { Metadata } from "next"

import { PagePlaceholder } from "@/components/layout/page-placeholder"

export const metadata: Metadata = { title: "Recuperar a palavra-passe" }

export default function Page() {
  return (
    <PagePlaceholder
      title="Recuperar a palavra-passe"
      description="Pedido de um link por email para escolher uma nova palavra-passe (UC08)."
      userStory="Sprint C"
    />
  )
}
