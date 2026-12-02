import type { Metadata } from "next"

import { PagePlaceholder } from "@/components/layout/page-placeholder"

export const metadata: Metadata = { title: "Agenda" }

export default function Page() {
  return (
    <PagePlaceholder
      title="Agenda"
      description="Próximos workshops e webinars."
      userStory="US_B007"
    />
  )
}
