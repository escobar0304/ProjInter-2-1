"use client"

import { Pencil, Plus, Trash2 } from "lucide-react"
import { useState, type FormEvent } from "react"

import { AdminHeading } from "@/components/admin/admin-shell"
import { ConfirmDialog } from "@/components/admin/confirm-dialog"
import { Feedback, SelectField, TextField } from "@/components/admin/fields"
import { StatusBadge } from "@/components/admin/status-badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { useAdminForm } from "@/hooks/use-admin-form"
import { useAdminCategories, useRemoveCategory, useSaveCategory } from "@/hooks/use-admin"
import {
  STATUSES,
  categoryFormSchema,
  categoryToForm,
  removalMessage,
  type AdminCategory,
} from "@/lib/admin"
import { ApiError } from "@/lib/api"

/** Gestão das categorias da biblioteca (UC34, RF27). */
export function CategoriesAdmin() {
  const { data, isPending, isError, refetch } = useAdminCategories()
  const remove = useRemoveCategory()
  const [editing, setEditing] = useState<AdminCategory | "new" | null>(null)
  const [feedback, setFeedback] = useState({ text: "", error: false })

  function handleRemove(category: AdminCategory) {
    const name = category.translations.pt?.name ?? `Categoria ${category.id}`
    remove.mutate(category.id, {
      onSuccess: (removal) => setFeedback({ text: removalMessage(removal, name), error: false }),
      onError: (error) =>
        setFeedback({
          text: error instanceof ApiError ? error.message : "Não foi possível remover.",
          error: true,
        }),
    })
  }

  return (
    <>
      <AdminHeading
        title="Categorias"
        description="Os tipos de publicação da biblioteca virtual (ex.: guias, artigos, vídeos)."
        action={
          <Button onClick={() => setEditing("new")} disabled={editing === "new"}>
            <Plus aria-hidden="true" />
            Nova categoria
          </Button>
        }
      />
      <div className="grid gap-6">
        {editing ? (
          <CategoryForm
            key={editing === "new" ? "new" : editing.id}
            category={editing === "new" ? undefined : editing}
            onDone={(text) => {
              setEditing(null)
              setFeedback({ text, error: false })
            }}
            onCancel={() => setEditing(null)}
          />
        ) : null}
        <Feedback message={feedback.text} error={feedback.error} />
        {isPending ? <p role="status">A carregar as categorias…</p> : null}
        {isError ? (
          <div role="alert" className="grid justify-items-start gap-3">
            <p>Não foi possível carregar as categorias.</p>
            <Button onClick={() => refetch()}>Tentar novamente</Button>
          </div>
        ) : null}
        {data?.length === 0 ? <p>Ainda não há categorias. Cria a primeira.</p> : null}
        {data && data.length > 0 ? (
          <ul className="grid gap-3 sm:grid-cols-2">
            {data.map((category) => {
              const name = category.translations.pt?.name ?? `Categoria ${category.id}`
              return (
                <li key={category.id}>
                  <Card className="h-full py-4">
                    <CardContent className="grid gap-3">
                      <div className="flex items-start justify-between gap-3">
                        <div className="min-w-0">
                          <p className="font-medium break-words">{name}</p>
                          <p className="text-sm text-muted-foreground">
                            {category.translations.en?.name ?? "Sem tradução em inglês"} ·{" "}
                            {category.publication_count === 1
                              ? "1 publicação"
                              : `${category.publication_count} publicações`}
                          </p>
                        </div>
                        <StatusBadge status={category.status} />
                      </div>
                      <div className="flex gap-1">
                        <Button variant="ghost" size="sm" onClick={() => setEditing(category)}>
                          <Pencil aria-hidden="true" />
                          Editar<span className="sr-only"> {name}</span>
                        </Button>
                        <ConfirmDialog
                          title={`Remover «${name}»?`}
                          description={
                            category.publication_count > 0
                              ? "Esta categoria tem publicações: vai ser arquivada em vez de apagada."
                              : "A categoria vai ser apagada."
                          }
                          onConfirm={() => handleRemove(category)}
                          trigger={
                            <Button variant="ghost" size="sm" className="text-destructive">
                              <Trash2 aria-hidden="true" />
                              Remover<span className="sr-only"> {name}</span>
                            </Button>
                          }
                        />
                      </div>
                    </CardContent>
                  </Card>
                </li>
              )
            })}
          </ul>
        ) : null}
      </div>
    </>
  )
}

function CategoryForm({
  category,
  onDone,
  onCancel,
}: {
  category?: AdminCategory
  onDone: (message: string) => void
  onCancel: () => void
}) {
  const form = useAdminForm(categoryFormSchema, categoryToForm(category), "categoria")
  const save = useSaveCategory()

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const values = form.validate()
    if (!values) return
    save.mutate(
      { values, id: category?.id },
      {
        onSuccess: (saved) =>
          onDone(`«${saved.translations.pt?.name}» foi ${category ? "guardada" : "criada"}.`),
        onError: form.fail,
      },
    )
  }

  return (
    <Card>
      <CardContent>
        <form
          onSubmit={submit}
          noValidate
          className="grid gap-5"
          aria-labelledby="categoria-form-title"
        >
          <h2 id="categoria-form-title" className="text-lg font-semibold">
            {category ? "Editar categoria" : "Nova categoria"}
          </h2>
          <fieldset disabled={save.isPending} className="grid min-w-0 gap-4 sm:grid-cols-3">
            <legend className="sr-only">Dados da categoria</legend>
            <TextField label="Nome em português" {...form.field("name_pt")} />
            <TextField
              label="Nome em inglês"
              help="Opcional. Vazio remove a tradução."
              {...form.field("name_en")}
            />
            <SelectField label="Estado" options={STATUSES} {...form.field("status")} />
          </fieldset>
          <Feedback message={form.message.text} error={form.message.error} />
          <div className="flex flex-wrap gap-2">
            <Button type="submit" disabled={save.isPending}>
              {save.isPending ? "A guardar…" : category ? "Guardar alterações" : "Criar categoria"}
            </Button>
            <Button type="button" variant="outline" onClick={onCancel}>
              Cancelar
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}
