"use client"

import { Button } from "@/components/ui/button"
import { ProfileForm } from "@/components/profile/profile-form"
import { ResultsExport } from "@/components/profile/results-export"
import { useI18n } from "@/hooks/use-i18n"
import { useProfile } from "@/hooks/use-profile"

export function ProfileView() {
  const { data, isPending, isError, refetch } = useProfile()
  const { t } = useI18n()
  return (
    <section className="mx-auto w-full max-w-3xl px-4 py-10 sm:py-14">
      <h1 className="mb-8 text-3xl font-semibold tracking-tight">{t("O meu perfil")}</h1>
      {isPending && <p role="status">{t("A carregar os teus dados…")}</p>}
      {isError && (
        <div role="alert" className="grid gap-4">
          <p>{t("Não foi possível carregar o perfil. Tenta novamente.")}</p>
          <Button onClick={() => refetch()} className="justify-self-start">
            {t("Tentar novamente")}
          </Button>
        </div>
      )}
      {/* Mudar o idioma no cabeçalho também muda o perfil: o formulário recomeça com ele. */}
      {data && (
        <div className="grid gap-8">
          <ProfileForm key={`${data.id}-${data.preferred_language}`} profile={data} />
          <ResultsExport />
        </div>
      )}
    </section>
  )
}
