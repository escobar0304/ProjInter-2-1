"use client"

import { Download } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { useI18n } from "@/hooks/use-i18n"
import { API_BASE } from "@/lib/api"

/** GET /users/me/results.csv (US_C014): o browser descarrega o ficheiro com a sessão. */
export const RESULTS_CSV_URL = `${API_BASE}/users/me/results.csv`

/**
 * Botão «Exportar CSV» (US_C014, RF44, RF46): as minhas tentativas e respostas, uma linha por
 * resposta. Exportado à parte para o histórico (US_C009) o poder usar também.
 */
export function ResultsExportButton() {
  const { t } = useI18n()
  return (
    <Button asChild variant="outline" className="h-11 justify-self-start">
      <a href={RESULTS_CSV_URL} download>
        <Download aria-hidden="true" />
        {t("Exportar CSV")}
      </a>
    </Button>
  )
}

/** Cartão do perfil com a exportação dos resultados. */
export function ResultsExport() {
  const { t } = useI18n()
  return (
    <Card>
      <CardContent className="grid gap-3">
        <h2 className="text-lg font-semibold">{t("Os meus resultados")}</h2>
        <p className="text-muted-foreground">
          {t(
            "Descarrega as tuas tentativas e respostas num ficheiro CSV, que abre no Excel ou noutra folha de cálculo. A coluna «Correta» só fica preenchida quando já não tens tentativas desse questionário.",
          )}
        </p>
        <ResultsExportButton />
      </CardContent>
    </Card>
  )
}
