import type { Metadata } from "next"
import { Suspense } from "react"

import { ResourceEditor } from "@/components/admin/resource-editor"

export const metadata: Metadata = { title: "Recurso formativo" }

export default function Page() {
  return (
    <Suspense fallback={<p role="status">A carregar…</p>}>
      <ResourceEditor />
    </Suspense>
  )
}
