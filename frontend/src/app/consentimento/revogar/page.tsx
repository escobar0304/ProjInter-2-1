import type { Metadata } from "next"
import { Suspense } from "react"

import { ConsentRevocation } from "@/components/account/consent-revocation"
import { DocumentTitle } from "@/components/layout/document-title"
import { Loading } from "@/components/layout/loading"

export const metadata: Metadata = { title: "Retirar a autorização" }

/**
 * Retirar a autorização (UC06, US_C019): o link do email enviado depois de aceitar abre esta página com ?token=.
 * Não aparece na navegação. O useSearchParams precisa do Suspense no export estático.
 */
export default function Page() {
  return (
    <section className="mx-auto flex w-full max-w-6xl justify-center px-4 py-8 md:py-20">
      <DocumentTitle title="Retirar a autorização" />
      <div className="w-full max-w-md">
        <Suspense fallback={<Loading />}>
          <ConsentRevocation />
        </Suspense>
      </div>
    </section>
  )
}
