import type { Metadata } from "next"

import { HealthAreasAdmin } from "@/components/admin/health-areas-admin"

export const metadata: Metadata = { title: "Áreas de saúde" }

export default function Page() {
  return <HealthAreasAdmin />
}
