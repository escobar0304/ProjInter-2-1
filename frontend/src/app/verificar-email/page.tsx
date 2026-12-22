import type { Metadata } from "next"
import { Suspense } from "react"

import { DocumentTitle } from "@/components/layout/document-title"
import { Loading } from "@/components/layout/loading"
import { VerifyEmail } from "@/components/auth/verify-email"

export const metadata: Metadata = { title: "Confirmar email" }

/**
 * Email Verification (UC04): o link do email de confirmação abre esta página com ?token=.
 * Não aparece na navegação. O useSearchParams precisa do Suspense no export estático.
 */
export default function Page() {
  return (
    <>
      <DocumentTitle title="Confirmar email" />
      <section className="mx-auto flex w-full max-w-6xl justify-center px-4 py-8 md:py-20">
        <div className="w-full max-w-md">
          <Suspense fallback={<Loading />}>
            <VerifyEmail />
          </Suspense>
        </div>
      </section>
    </>
  )
}
