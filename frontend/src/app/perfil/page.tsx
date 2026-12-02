import type { Metadata } from "next"

import { PagePlaceholder } from "@/components/layout/page-placeholder"

export const metadata: Metadata = { title: "O meu perfil" }

export default function Page() {
  return (
    <PagePlaceholder
      title="O meu perfil"
      description="Consulta e atualização dos dados pessoais."
      userStory="US_B008"
    />
  )
}
