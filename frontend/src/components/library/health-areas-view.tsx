"use client"

import { HeartPulse } from "lucide-react"
import { Card, CardContent, CardHeader } from "@/components/ui/card"
import { useHealthAreas } from "@/hooks/use-library"
import { useI18n } from "@/hooks/use-i18n"
import { LibrarySection, LibraryFeedback } from "./library-section"

export function HealthAreasView() {
  const { t } = useI18n()
  const { data, isPending, isError, refetch } = useHealthAreas()
  return (
    <LibrarySection
      title={t("Áreas de saúde")}
      description={t("Descobre os temas das atividades da plataforma.")}
    >
      <LibraryFeedback isPending={isPending} isError={isError} onRetry={() => refetch()} />
      {data?.length === 0 && <p role="status">{t("Ainda não há áreas de saúde publicadas.")}</p>}
      {data && (
        <ul className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
          {data.map((area) => (
            <li key={area.id}>
              <Card className="h-full">
                <CardHeader>
                  <HeartPulse className="mb-3 size-8 text-primary" aria-hidden="true" />
                  <h2 className="text-xl font-semibold">{area.title}</h2>
                  {area.subtitle && <p className="text-sm font-medium">{area.subtitle}</p>}
                </CardHeader>
                {area.description && (
                  <CardContent>
                    <p className="leading-relaxed text-muted-foreground">{area.description}</p>
                  </CardContent>
                )}
              </Card>
            </li>
          ))}
        </ul>
      )}
    </LibrarySection>
  )
}
