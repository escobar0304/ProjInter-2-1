import type { Metadata } from "next"

import { PagePlaceholder } from "@/components/layout/page-placeholder"

export const metadata: Metadata = { title: "Criar conta" }

export default function Page() {
  return (
    <PagePlaceholder
      title="Criar conta"
      description="Registo na plataforma, com o pedido de consentimento parental para menores."
      userStory="US_B005"
    />
  )
}
