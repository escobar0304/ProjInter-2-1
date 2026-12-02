import type { Metadata } from "next"

import { PagePlaceholder } from "@/components/layout/page-placeholder"

export const metadata: Metadata = { title: "Áreas de saúde" }

export default function Page() {
  return (
    <PagePlaceholder
      title="Áreas de saúde"
      description="Os temas da formação disponíveis na plataforma."
      userStory="US_B007"
    />
  )
}
