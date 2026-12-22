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
import { useI18n } from "@/hooks/use-i18n"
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
  const { t, tr } = useI18n()

  function handleRemove(category: AdminCategory) {
    const name = category.translations.pt?.name ?? t("Categoria {id}", { id: category.id })
    remove.mutate(category.id, {
      onSuccess: (removal) => setFeedback({ text: removalMessage(removal, name, t), error: false }),
      onError: (error) =>
        setFeedback({
          text: error instanceof ApiError ? tr(error.message) : t("Não foi possível remover."),
          error: true,
        }),
    })
  }

  return (
    <>
      <AdminHeading
        title={t("Categorias")}
        description={t(
          "Os tipos de publicação da biblioteca virtual (ex.: guias, artigos, vídeos).",
        )}
        action={
          <Button onClick={() => setEditing("new")} disabled={editing === "new"}>
            <Plus aria-hidden="true" />
            {t("Nova categoria")}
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
        {isPending ? <p role="status">{t("A carregar as categorias…")}</p> : null}
        {isError ? (
          <div role="alert" className="grid justify-items-start gap-3">
            <p>{t("Não foi possível carregar as categorias.")}</p>
            <Button onClick={() => refetch()}>{t("Tentar novamente")}</Button>
          </div>
        ) : null}
        {data?.length === 0 ? <p>{t("Ainda não há categorias. Cria a primeira.")}</p> : null}
        {data && data.length > 0 ? (
          <ul className="grid gap-3 sm:grid-cols-2">
            {data.map((category) => {
              const name =
                category.translations.pt?.name ?? t("Categoria {id}", { id: category.id })
              return (
                <li key={category.id}>
                  <Card className="h-full py-4">
                    <CardContent className="grid gap-3">
                      <div className="flex items-start justify-between gap-3">
                        <div className="min-w-0">
                          <p className="font-medium break-words">{name}</p>
                          <p className="text-sm text-muted-foreground">
                            {category.translations.en?.name ?? t("Sem tradução em inglês")} ·{" "}
                            {category.publication_count === 1
                              ? t("1 publicação")
                              : t("{count} publicações", { count: category.publication_count })}
                          </p>
                        </div>
                        <StatusBadge status={category.status} />
                      </div>
                      <div className="flex gap-1">
                        <Button variant="ghost" size="sm" onClick={() => setEditing(category)}>
                          <Pencil aria-hidden="true" />
                          {t("Editar")}
                          <span className="sr-only"> {name}</span>
                        </Button>
                        <ConfirmDialog
                          title={t("Remover «{name}»?", { name })}
                          description={
                            category.publication_count > 0
                              ? t(
                                  "Esta categoria tem publicações: vai ser arquivada em vez de apagada.",
                                )
                              : t("A categoria vai ser apagada.")
                          }
                          onConfirm={() => handleRemove(category)}
                          trigger={
                            <Button variant="ghost" size="sm" className="text-destructive">
                              <Trash2 aria-hidden="true" />
                              {t("Remover")}
                              <span className="sr-only"> {name}</span>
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
  const { t } = useI18n()

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const values = form.validate()
    if (!values) return
    save.mutate(
      { values, id: category?.id },
      {
        onSuccess: (saved) =>
          onDone(
            category
              ? t("«{name}» foi guardada.", { name: saved.translations.pt?.name ?? "" })
              : t("«{name}» foi criada.", { name: saved.translations.pt?.name ?? "" }),
          ),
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
            {category ? t("Editar categoria") : t("Nova categoria")}
          </h2>
          <fieldset disabled={save.isPending} className="grid min-w-0 gap-4 sm:grid-cols-3">
            <legend className="sr-only">{t("Dados da categoria")}</legend>
            <TextField label="Nome em português" {...form.field("name_pt")} />
            <TextField
              label="Nome em inglês"
              help={t("Opcional. Vazio remove a tradução.")}
              {...form.field("name_en")}
            />
            <SelectField label="Estado" options={STATUSES} {...form.field("status")} />
          </fieldset>
          <Feedback message={form.message.text} error={form.message.error} />
          <div className="flex flex-wrap gap-2">
            <Button type="submit" disabled={save.isPending}>
              {save.isPending
                ? t("A guardar…")
                : category
                  ? t("Guardar alterações")
                  : t("Criar categoria")}
            </Button>
            <Button type="button" variant="outline" onClick={onCancel}>
              {t("Cancelar")}
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}
