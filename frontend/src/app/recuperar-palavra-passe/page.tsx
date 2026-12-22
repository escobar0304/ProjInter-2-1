import type { Metadata } from "next"

import { PasswordResetRequest } from "@/components/account/password-reset-request"
import { DocumentTitle } from "@/components/layout/document-title"

export const metadata: Metadata = { title: "Recuperar a palavra-passe" }

/** Recuperação da palavra-passe (UC08, US_C019): pede um link por email. */
export default function Page() {
  return (
    <section className="mx-auto flex w-full max-w-6xl justify-center px-4 py-8 md:py-20">
      <DocumentTitle title="Recuperar a palavra-passe" />
      <div className="w-full max-w-md">
        <PasswordResetRequest />
      </div>
    </section>
  )
}
