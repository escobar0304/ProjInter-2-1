import type { Metadata } from "next"
import { Suspense } from "react"

import { ConsentDecision } from "@/components/account/consent-decision"
import { DocumentTitle } from "@/components/layout/document-title"
import { Loading } from "@/components/layout/loading"

export const metadata: Metadata = { title: "Autorização parental" }

/**
 * Consentimento parental (UC05, US_C019): o link do email do encarregado de educação abre esta página com ?token=.
 * Não aparece na navegação. O useSearchParams precisa do Suspense no export estático.
 */
export default function Page() {
  return (
    <section className="mx-auto flex w-full max-w-6xl justify-center px-4 py-8 md:py-20">
      <DocumentTitle title="Autorização parental" />
      <div className="w-full max-w-2xl">
        <Suspense fallback={<Loading />}>
          <ConsentDecision />
        </Suspense>
      </div>
    </section>
  )
}
