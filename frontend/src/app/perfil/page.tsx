import type { Metadata } from "next"

import { DocumentTitle } from "@/components/layout/document-title"
import { ProfileView } from "@/components/profile/profile-view"

export const metadata: Metadata = { title: "O meu perfil" }

export default function Page() {
  return (
    <>
      <DocumentTitle title="O meu perfil" />
      <ProfileView />
    </>
  )
}
