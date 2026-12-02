import type { Metadata } from "next"

import { PagePlaceholder } from "@/components/layout/page-placeholder"

export const metadata: Metadata = { title: "Notícias" }

export default function Page() {
  return (
    <PagePlaceholder
      title="Notícias"
      description="Novidades e publicações da biblioteca virtual."
      userStory="US_B007"
    />
  )
}
