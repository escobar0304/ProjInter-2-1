import { CircleCheck, Mail, ShieldCheck } from "lucide-react"
import type { Metadata } from "next"

import { RegisterForm } from "@/components/auth/register-form"

export const metadata: Metadata = { title: "Criar conta" }

const steps = [
  { icon: Mail, text: "Confirmas o teu email no link que te enviamos." },
  {
    icon: ShieldCheck,
    text: "Se tiveres menos de 18 anos, o teu encarregado de educação recebe um pedido de autorização.",
  },
  { icon: CircleCheck, text: "Quando estiver tudo confirmado, a conta fica ativa e podes entrar." },
]

/** Registo (UC01), segundo o protótipo da US_B001 (ecrãs 01 e 02). */
export default function Page() {
  return (
    <section className="mx-auto grid w-full max-w-6xl gap-8 px-4 py-8 md:grid-cols-[minmax(0,1fr)_minmax(0,35rem)] md:gap-16 md:py-12">
      <div className="grid content-start gap-4">
        <h1 className="text-4xl font-semibold tracking-tight md:text-5xl">Criar conta</h1>
        <p className="text-muted-foreground md:text-lg">
          Regista-te para fazeres os workshops e webinars, responderes aos questionários e ganhares
          badges e certificados.
        </p>
        <div className="mt-4 hidden gap-3 md:grid">
          <h2 className="text-lg font-semibold">Como funciona</h2>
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
      <RegisterForm />
    </section>
  )
}
