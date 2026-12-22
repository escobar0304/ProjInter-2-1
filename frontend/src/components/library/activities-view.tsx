"use client"

import { CalendarDays, ExternalLink } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader } from "@/components/ui/card"
import { useActivities } from "@/hooks/use-library"
import { formatLibraryDate } from "@/lib/library"
import { useI18n } from "@/hooks/use-i18n"
import { LibrarySection, LibraryFeedback } from "./library-section"

export function ActivitiesView() {
  const { t, locale } = useI18n()
  const { data, isPending, isError, refetch } = useActivities()
  return (
    <LibrarySection
      title={t("Agenda")}
      description={t("Consulta as próximas atividades. Horas de Portugal continental.")}
    >
      <LibraryFeedback isPending={isPending} isError={isError} onRetry={() => refetch()} />
      {data?.length === 0 && (
        <p role="status">{t("Não há atividades futuras publicadas. Volta em breve.")}</p>
      )}
      {data && (
        <ul className="space-y-5">
          {data.map((item) => (
            <li key={item.id}>
              <Card>
                <CardHeader>
                  <div className="flex items-start gap-4">
                    <CalendarDays
                      className="mt-1 size-7 shrink-0 text-primary"
                      aria-hidden="true"
                    />
                    <div className="space-y-2">
                      <time
                        dateTime={item.starts_at}
                        className="text-sm font-medium text-muted-foreground"
                      >
                        {formatLibraryDate(item.starts_at, true, locale)}
                      </time>
                      <h2 className="text-xl font-semibold">{item.title}</h2>
                    </div>
                  </div>
                </CardHeader>
                <CardContent className="space-y-4">
                  {item.description && (
                    <p className="max-w-3xl leading-relaxed text-muted-foreground">
                      {item.description}
                    </p>
                  )}
                  {item.url && (
                    <Button asChild variant="outline">
                      <a href={item.url}>
                        {t("Consultar atividade")}
                        <span className="sr-only"> — {item.title}</span>
                        <ExternalLink aria-hidden="true" />
                      </a>
                    </Button>
                  )}
                </CardContent>
              </Card>
            </li>
          ))}
        </ul>
      )}
    </LibrarySection>
  )
}
