"use client"

import { Check, CircleCheck, Info } from "lucide-react"
import Link from "next/link"
import { useEffect, useRef } from "react"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import type { RegisterResponse } from "@/lib/auth"
import { cn } from "@/lib/utils"

type Step = { title: string; description: string; state: "done" | "current" | "todo" }

/**
 * Conta criada: o que falta para a Account Activation (fluxograma do registo).
 * O foco passa para o título, para quem usa leitor de ecrã saber que o formulário terminou.
 */
export function RegisterSuccess({ result }: { result: RegisterResponse }) {
  const titleRef = useRef<HTMLHeadingElement>(null)

  useEffect(() => {
    titleRef.current?.focus()
  }, [])

  const steps: Step[] = [
    { title: "Dados enviados", description: "Recebemos os teus dados de registo.", state: "done" },
    {
      title: "Confirma o teu email",
      description: `Enviámos um link para ${result.email}. É válido durante 24 horas.`,
      state: "current",
    },
  ]
  if (result.is_minor && result.guardian_email) {
    steps.push({
      title: "Autorização do encarregado de educação",
      description: `Pedimos a autorização a ${result.guardian_email}. O pedido é válido durante 7 dias.`,
      state: "todo",
    })
  }

  return (
    <Card>
      <CardContent className="grid gap-6">
        <span className="flex size-12 items-center justify-center rounded-full bg-success-surface text-success">
          <CircleCheck className="size-6" aria-hidden="true" />
        </span>
        <div className="grid gap-2">
          <h2
            ref={titleRef}
            tabIndex={-1}
            className="text-2xl font-semibold tracking-tight outline-none"
          >
            Conta criada
          </h2>
          <p className="text-muted-foreground">
            Falta pouco. A conta fica ativa quando{" "}
            {steps.length > 2
              ? "estes dois passos estiverem concluídos"
              : "confirmares o teu email"}
            .
          </p>
        </div>

        <ol className="grid gap-4">
          {steps.map((step, index) => (
            <li key={step.title} className="flex items-start gap-3">
              <span
                className={cn(
                  "flex size-8 shrink-0 items-center justify-center rounded-full border text-sm font-medium",
                  step.state === "done" && "border-success bg-success-surface text-success",
                  step.state === "current" && "border-primary bg-primary text-primary-foreground",
                  step.state === "todo" && "bg-card text-muted-foreground",
                )}
              >
                {step.state === "done" ? (
                  <Check className="size-4" aria-hidden="true" />
                ) : (
                  index + 1
                )}
              </span>
              <div className="grid gap-0.5">
                <p className="font-medium">
                  {step.title}
                  <span className="sr-only">
                    {step.state === "done"
                      ? " (concluído)"
                      : step.state === "current"
                        ? " (agora)"
                        : " (a seguir)"}
                  </span>
                </p>
                <p className="text-sm text-muted-foreground">{step.description}</p>
              </div>
            </li>
          ))}
        </ol>

        <Alert variant="info" role="status">
          <Info aria-hidden="true" />
          <AlertTitle>Não recebeste o email?</AlertTitle>
          <AlertDescription>Vê a pasta de spam. O link chega em poucos minutos.</AlertDescription>
        </Alert>

        <div className="flex flex-col gap-3 sm:flex-row">
          <Button asChild size="lg" variant="outline" className="h-11">
            <Link href="/entrar">Ir para a página de entrada</Link>
          </Button>
          <Button asChild size="lg" variant="ghost" className="h-11">
            <Link href="/">Voltar ao início</Link>
          </Button>
        </div>
      </CardContent>
    </Card>
  )
}
