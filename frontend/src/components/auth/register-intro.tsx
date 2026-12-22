"use client"

import { CircleCheck, Mail, ShieldCheck } from "lucide-react"

import { useI18n } from "@/hooks/use-i18n"

/** Texto ao lado do formulário de registo (US_B001, ecrãs 01 e 02). */
export function RegisterIntro() {
  const { t } = useI18n()
  const steps = [
    { icon: Mail, text: t("Confirmas o teu email no link que te enviamos.") },
    {
      icon: ShieldCheck,
      text: t(
        "Se tiveres menos de 18 anos, o teu encarregado de educação recebe um pedido de autorização.",
      ),
    },
    {
      icon: CircleCheck,
      text: t("Quando estiver tudo confirmado, a conta fica ativa e podes entrar."),
    },
  ]

  return (
    <div className="grid content-start gap-4">
      <h1 className="text-4xl font-semibold tracking-tight md:text-5xl">{t("Criar conta")}</h1>
      <p className="text-muted-foreground md:text-lg">
        {t(
          "Regista-te para fazeres os workshops e webinars, responderes aos questionários e ganhares badges e certificados.",
        )}
      </p>
      <div className="mt-4 hidden gap-3 md:grid">
        <h2 className="text-lg font-semibold">{t("Como funciona")}</h2>
        <ul className="grid gap-3">
          {steps.map(({ icon: Icon, text }) => (
            <li key={text} className="flex items-start gap-3">
              <Icon className="mt-0.5 size-5 shrink-0 text-primary" aria-hidden="true" />
              <span>{text}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}
