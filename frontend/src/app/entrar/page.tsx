import type { Metadata } from "next"

import { DocumentTitle } from "@/components/layout/document-title"
import { LoginForm } from "@/components/auth/login-form"

export const metadata: Metadata = { title: "Entrar" }

/** Início de sessão (UC07). Depois do login, volta à página indicada em ?proximo=. */
export default function Page() {
  return (
    <>
      <DocumentTitle title="Entrar" />
      <section className="mx-auto flex w-full max-w-6xl justify-center px-4 py-8 md:py-20">
        <div className="w-full max-w-md">
          <LoginForm />
        </div>
      </section>
    </>
  )
}
