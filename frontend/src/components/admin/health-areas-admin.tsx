"use client"

import { Pencil, Plus, Trash2 } from "lucide-react"
import { useState, type FormEvent } from "react"

import { AdminHeading } from "@/components/admin/admin-shell"
import { ConfirmDialog } from "@/components/admin/confirm-dialog"
import {
  Feedback,
  LanguageGroup,
  SelectField,
  TextAreaField,
  TextField,
} from "@/components/admin/fields"
import { StatusBadge } from "@/components/admin/status-badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { useAdminForm } from "@/hooks/use-admin-form"
import { useI18n } from "@/hooks/use-i18n"
import { useAdminHealthAreas, useRemoveHealthArea, useSaveHealthArea } from "@/hooks/use-admin"
import {
  STATUSES,
  healthAreaFormSchema,
  healthAreaToForm,
  removalMessage,
  type AdminHealthArea,
} from "@/lib/admin"
import { ApiError } from "@/lib/api"

/** Gestão das áreas de saúde (UC33, RF27). */
export function HealthAreasAdmin() {
  const { data, isPending, isError, refetch } = useAdminHealthAreas()
  const remove = useRemoveHealthArea()
  const { t, tr } = useI18n()
  const [editing, setEditing] = useState<AdminHealthArea | "new" | null>(null)
  const [feedback, setFeedback] = useState({ text: "", error: false })

  function handleRemove(area: AdminHealthArea) {
    const name = area.translations.pt?.title ?? t("Área {id}", { id: area.id })
    remove.mutate(area.id, {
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
        title={t("Áreas de saúde")}
        description={t("Os temas em que se organizam os recursos e a biblioteca.")}
        action={
          <Button onClick={() => setEditing("new")} disabled={editing === "new"}>
            <Plus aria-hidden="true" />
            {t("Nova área")}
          </Button>
        }
      />
      <div className="grid gap-6">
        {editing ? (
          <HealthAreaForm
            key={editing === "new" ? "new" : editing.id}
            area={editing === "new" ? undefined : editing}
            onDone={(text) => {
              setEditing(null)
              setFeedback({ text, error: false })
            }}
            onCancel={() => setEditing(null)}
          />
        ) : null}
        <Feedback message={feedback.text} error={feedback.error} />
        {isPending ? <p role="status">{t("A carregar as áreas de saúde…")}</p> : null}
        {isError ? (
          <div role="alert" className="grid justify-items-start gap-3">
            <p>{t("Não foi possível carregar as áreas de saúde.")}</p>
            <Button onClick={() => refetch()}>{t("Tentar novamente")}</Button>
          </div>
        ) : null}
        {data?.length === 0 ? <p>{t("Ainda não há áreas de saúde. Cria a primeira.")}</p> : null}
        {data && data.length > 0 ? (
          <ul className="grid gap-3">
            {data.map((area) => {
              const name = area.translations.pt?.title ?? t("Área {id}", { id: area.id })
              return (
                <li key={area.id}>
                  <Card className="py-4">
                    <CardContent className="flex flex-wrap items-center gap-x-4 gap-y-2">
                      <div className="min-w-0 flex-1 basis-56">
                        <p className="font-medium break-words">{name}</p>
                        <p className="text-sm text-muted-foreground">
                          {area.resource_count === 1
                            ? t("1 recurso")
                            : t("{count} recursos", { count: area.resource_count })}
                          {area.translations.en ? t(" · com tradução em inglês") : ""}
                        </p>
                      </div>
                      <StatusBadge status={area.status} />
                      <div className="flex gap-1">
                        <Button variant="ghost" size="sm" onClick={() => setEditing(area)}>
                          <Pencil aria-hidden="true" />
                          {t("Editar")}
                          <span className="sr-only"> {name}</span>
                        </Button>
                        <ConfirmDialog
                          title={t("Remover «{name}»?", { name })}
                          description={
                            area.resource_count > 0
                              ? t(
                                  "Esta área tem recursos: vai ser arquivada em vez de apagada, para não perder o histórico.",
                                )
                              : t("A área e os seus textos vão ser apagados.")
                          }
                          onConfirm={() => handleRemove(area)}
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

function HealthAreaForm({
  area,
  onDone,
  onCancel,
}: {
  area?: AdminHealthArea
  onDone: (message: string) => void
  onCancel: () => void
}) {
  const form = useAdminForm(healthAreaFormSchema, healthAreaToForm(area), "area")
  const save = useSaveHealthArea()
  const { t } = useI18n()

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const values = form.validate()
    if (!values) return
    save.mutate(
      { values, id: area?.id },
      {
        onSuccess: (saved) =>
          onDone(
            area
              ? t("«{name}» foi guardada.", { name: saved.translations.pt?.title ?? "" })
              : t("«{name}» foi criada.", { name: saved.translations.pt?.title ?? "" }),
          ),
        onError: form.fail,
      },
    )
  }

  return (
    <Card>
      <CardContent>
        <form onSubmit={submit} noValidate className="grid gap-5" aria-labelledby="area-form-title">
          <h2 id="area-form-title" className="text-lg font-semibold">
            {area ? t("Editar área de saúde") : t("Nova área de saúde")}
          </h2>
          <fieldset disabled={save.isPending} className="grid min-w-0 gap-5">
            <legend className="sr-only">{t("Dados da área de saúde")}</legend>
            <div className="grid gap-4 lg:grid-cols-2">
              <LanguageGroup language="pt">
                <TextField label="Título" {...form.field("title_pt")} />
                <TextField label="Subtítulo" {...form.field("subtitle_pt")} />
                <TextAreaField label="Descrição" {...form.field("description_pt")} />
              </LanguageGroup>
              <LanguageGroup language="en">
                <TextField label="Title" {...form.field("title_en")} />
                <TextField label="Subtitle" {...form.field("subtitle_en")} />
                <TextAreaField label="Description" {...form.field("description_en")} />
              </LanguageGroup>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <SelectField
                label="Estado"
                options={STATUSES}
                help={t("Só as áreas publicadas aparecem no site.")}
                {...form.field("status")}
              />
              <TextField
                type="url"
                label="Ícone (endereço)"
                placeholder={t("https://… ou /uploads/…")}
                {...form.field("icon_url")}
              />
              <TextField type="url" label="Imagem (endereço)" {...form.field("image_url")} />
              <TextField type="url" label="Vídeo (endereço)" {...form.field("video_url")} />
            </div>
          </fieldset>
          <Feedback message={form.message.text} error={form.message.error} />
          <div className="flex flex-wrap gap-2">
            <Button type="submit" disabled={save.isPending}>
              {save.isPending ? t("A guardar…") : area ? t("Guardar alterações") : t("Criar área")}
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
