import { Construction } from "lucide-react"

import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"

type PagePlaceholderProps = {
  title: string
  description: string
  /** User Story que implementa a página, ex.: "US_B007". */
  userStory: string
}

/** Página ainda por implementar, com a User Story responsável. */
export function PagePlaceholder({ title, description, userStory }: PagePlaceholderProps) {
  return (
    <section className="mx-auto w-full max-w-6xl px-4 py-12">
      <h1 className="text-3xl font-semibold tracking-tight">{title}</h1>
      <p className="mt-2 text-muted-foreground">{description}</p>
      <Card className="mt-8 border-dashed">
        <CardHeader className="flex flex-row items-center gap-3">
          <Construction className="size-5 text-muted-foreground" aria-hidden="true" />
          <div>
            <CardTitle className="text-base">Página em construção</CardTitle>
            <CardDescription>Implementada na {userStory}.</CardDescription>
          </div>
        </CardHeader>
      </Card>
    </section>
  )
}
