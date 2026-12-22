import type { Metadata } from "next"
import { Suspense } from "react"

import { PasswordResetConfirm } from "@/components/account/password-reset-confirm"
import { DocumentTitle } from "@/components/layout/document-title"
import { Loading } from "@/components/layout/loading"

export const metadata: Metadata = { title: "Palavra-passe nova" }

/**
 * Palavra-passe nova (UC08, US_C019): o link do email de recuperação abre esta página com ?token=.
 * Não aparece na navegação. O useSearchParams precisa do Suspense no export estático.
 */
export default function Page() {
  return (
    <section className="mx-auto flex w-full max-w-6xl justify-center px-4 py-8 md:py-20">
      <DocumentTitle title="Palavra-passe nova" />
      <div className="w-full max-w-md">
        <Suspense fallback={<Loading />}>
          <PasswordResetConfirm />
        </Suspense>
      </div>
    </section>
  )
}
