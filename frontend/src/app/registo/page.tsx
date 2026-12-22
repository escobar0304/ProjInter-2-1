import type { Metadata } from "next"

import { DocumentTitle } from "@/components/layout/document-title"
import { RegisterForm } from "@/components/auth/register-form"
import { RegisterIntro } from "@/components/auth/register-intro"

export const metadata: Metadata = { title: "Criar conta" }

/** Registo (UC01), segundo o protótipo da US_B001 (ecrãs 01 e 02). */
export default function Page() {
  return (
    <>
      <DocumentTitle title="Criar conta" />
      <section className="mx-auto grid w-full max-w-6xl gap-8 px-4 py-8 md:grid-cols-[minmax(0,1fr)_minmax(0,35rem)] md:gap-16 md:py-12">
        <RegisterIntro />
        <RegisterForm />
      </section>
    </>
  )
}
