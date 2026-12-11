"use client"

import { Button } from "@/components/ui/button"
import { ProfileForm } from "@/components/profile/profile-form"
import { useProfile } from "@/hooks/use-profile"

export function ProfileView() {
  const { data, isPending, isError, refetch } = useProfile()
  return (
    <section className="mx-auto w-full max-w-3xl px-4 py-10 sm:py-14">
      <h1 className="mb-8 text-3xl font-semibold tracking-tight">O meu perfil</h1>
      {isPending && <p role="status">A carregar os teus dados…</p>}
      {isError && (
        <div role="alert" className="grid gap-4">
          <p>Não foi possível carregar o perfil. Tenta novamente.</p>
          <Button onClick={() => refetch()} className="justify-self-start">
            Tentar novamente
          </Button>
        </div>
      )}
      {data && <ProfileForm key={data.id} profile={data} />}
    </section>
  )
}
