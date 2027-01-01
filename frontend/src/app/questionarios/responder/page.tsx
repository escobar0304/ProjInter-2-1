import type { Metadata } from "next"
import { Suspense } from "react"

import { DocumentTitle } from "@/components/layout/document-title"
import { Loading } from "@/components/layout/loading"
import { AnswerQuestionnaire } from "@/components/questionnaires/answer-questionnaire"

export const metadata: Metadata = { title: "Responder ao questionário" }

export default function Page() {
  return (
    <>
      <DocumentTitle title="Responder ao questionário" />
      <Suspense fallback={<Loading className="mx-auto w-full max-w-2xl px-4 py-12" />}>
        <AnswerQuestionnaire />
      </Suspense>
    </>
  )
}
