"use client"

import {
  ArrowDown,
  ArrowLeft,
  ArrowUp,
  ClipboardList,
  FileText,
  Pencil,
  Plus,
  Trash2,
} from "lucide-react"
import Link from "next/link"
import { useRouter, useSearchParams } from "next/navigation"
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
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { useAdminForm } from "@/hooks/use-admin-form"
import { useI18n } from "@/hooks/use-i18n"
import { useQuestionnaires } from "@/hooks/use-questionnaires"
import {
  useAddMaterial,
  useAdminHealthAreas,
  useAdminResource,
  useMoveLevel,
  useRemoveLevel,
  useRemoveMaterial,
  useSaveLevel,
  useSaveResource,
} from "@/hooks/use-admin"
import {
  RESOURCE_TYPES,
  STATUSES,
  levelFormSchema,
  levelToForm,
  materialFormSchema,
  resourceFormSchema,
  resourceToForm,
  type Level,
  type Resource,
} from "@/lib/admin"
import { ApiError } from "@/lib/api"
import { QUESTIONNAIRE_TYPES } from "@/lib/questionnaires"

/**
 * Criar e editar um recurso formativo (UC32, RF26): dados e textos, níveis e
 * materiais de apoio. O id vem em ?id= (export estático, sem rotas dinâmicas).
 */
export function ResourceEditor() {
  const searchParams = useSearchParams()
  const { t } = useI18n()
  const raw = searchParams.get("id")
  const id = raw && /^\d+$/.test(raw) ? Number(raw) : null
  const resource = useAdminResource(id)

  if (id === null) return <ResourceDetails />
  if (resource.isPending) return <p role="status">{t("A carregar o recurso…")}</p>
  if (resource.isError) {
    const notFound = resource.error instanceof ApiError && resource.error.status === 404
    return (
      <div role="alert" className="grid justify-items-start gap-3">
        <p>
          {notFound ? t("Este recurso não existe.") : t("Não foi possível carregar o recurso.")}
        </p>
        <Button asChild variant="outline">
          <Link href="/admin/recursos">{t("Voltar aos recursos")}</Link>
        </Button>
      </div>
    )
  }
  return (
    <div className="grid gap-8">
      <ResourceDetails key={resource.data.id} resource={resource.data} />
      <LevelsSection resource={resource.data} />
      <MaterialsSection resource={resource.data} />
      <QuestionnairesLink resource={resource.data} />
    </div>
  )
}

// --- Dados do recurso ----------------------------------------------------------------

function ResourceDetails({ resource }: { resource?: Resource }) {
  const router = useRouter()
  const { t } = useI18n()
  const areas = useAdminHealthAreas()
  const save = useSaveResource()
  const form = useAdminForm(resourceFormSchema, resourceToForm(resource), "recurso")
  const name = resource?.translations.pt?.name

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const values = form.validate()
    if (!values) return
    save.mutate(
      { values, id: resource?.id },
      {
        onSuccess: (saved) => {
          form.setMessage({
            text: resource
              ? t("Alterações guardadas.")
              : t("Recurso criado. Já podes acrescentar os níveis e os materiais."),
            error: false,
          })
          if (!resource) router.replace(`/admin/recursos/editar?id=${saved.id}`)
        },
        onError: form.fail,
      },
    )
  }

  const areaOptions = [
    { value: "", label: t("Escolhe a área de saúde") },
    ...(areas.data ?? []).map((area) => ({
      value: String(area.id),
      label: `${area.translations.pt?.title ?? t("Área {id}", { id: area.id })}${
        area.status === "published" ? "" : t(" (não publicada)")
      }`,
    })),
  ]

  return (
    <section aria-labelledby="recurso-titulo">
      <Button variant="ghost" size="sm" asChild className="mb-3 -ml-2">
        <Link href="/admin/recursos">
          <ArrowLeft aria-hidden="true" />
          {t("Recursos formativos")}
        </Link>
      </Button>
      <AdminHeading
        title={resource ? (name ?? t("Recurso")) : t("Novo recurso")}
        description={
          resource
            ? resource.enrollment_count === 1
              ? t("1 inscrição")
              : t("{count} inscrições", { count: resource.enrollment_count })
            : t("Começa pelos dados principais. Os níveis e os materiais acrescentam-se a seguir.")
        }
        action={resource ? <StatusBadge status={resource.status} /> : null}
      />
      <h2 id="recurso-titulo" className="sr-only">
        {t("Dados do recurso")}
      </h2>
      <Card>
        <CardContent>
          <form
            onSubmit={submit}
            noValidate
            className="grid gap-5"
            aria-label={t("Dados do recurso")}
          >
            <fieldset disabled={save.isPending} className="grid min-w-0 gap-5">
              <legend className="sr-only">{t("Dados do recurso")}</legend>
              <div className="grid gap-4 sm:grid-cols-3">
                <SelectField
                  label="Área de saúde"
                  options={areaOptions}
                  {...form.field("health_area_id")}
                />
                <SelectField label="Tipo" options={RESOURCE_TYPES} {...form.field("type")} />
                <SelectField
                  label="Estado"
                  options={STATUSES}
                  help={t("Para publicar, a área de saúde tem de estar publicada.")}
                  {...form.field("status")}
                />
              </div>
              <div className="grid gap-4 lg:grid-cols-2">
                <LanguageGroup language="pt">
                  <TextField label="Nome" {...form.field("name_pt")} />
                  <TextAreaField label="Descrição" {...form.field("description_pt")} />
                </LanguageGroup>
                <LanguageGroup language="en">
                  <TextField label="Name" {...form.field("name_en")} />
                  <TextAreaField label="Description" {...form.field("description_en")} />
                </LanguageGroup>
              </div>
              <div className="grid gap-4 sm:grid-cols-3">
                <TextField
                  type="url"
                  label="Gravação (vídeo)"
                  help={t("Para recursos sem níveis.")}
                  {...form.field("video_url")}
                />
                <TextField type="url" label="Imagem" {...form.field("image_url")} />
                <TextField type="url" label="Imagem do badge" {...form.field("badge_image_url")} />
              </div>
            </fieldset>
            <Feedback message={form.message.text} error={form.message.error} />
            <div>
              <Button type="submit" disabled={save.isPending}>
                {save.isPending
                  ? t("A guardar…")
                  : resource
                    ? t("Guardar alterações")
                    : t("Criar recurso")}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </section>
  )
}

// --- Níveis -------------------------------------------------------------------------------

function LevelsSection({ resource }: { resource: Resource }) {
  const [editing, setEditing] = useState<Level | "new" | null>(null)
  const { t, tr } = useI18n()
  const [feedback, setFeedback] = useState({ text: "", error: false })
  const move = useMoveLevel()
  const remove = useRemoveLevel()
  const levels = resource.levels
  const busy = move.isPending || remove.isPending

  function onError(error: unknown) {
    setFeedback({
      text: error instanceof ApiError ? tr(error.message) : t("Não foi possível alterar o nível."),
      error: true,
    })
  }

  /** Troca dois níveis de posição, passando por uma posição livre (a posição é única). */
  async function swap(index: number, offset: -1 | 1) {
    const level = levels[index]
    const other = levels[index + offset]
    const free = Math.max(...levels.map((item) => item.position)) + 1
    try {
      await move.mutateAsync({ id: level.id, position: free })
      await move.mutateAsync({ id: other.id, position: level.position })
      await move.mutateAsync({ id: level.id, position: other.position })
      setFeedback({ text: t("Ordem dos níveis atualizada."), error: false })
    } catch (error) {
      onError(error)
    }
  }

  return (
    <Card>
      <CardHeader className="flex flex-wrap items-center justify-between gap-3">
        <CardTitle className="text-lg">
          <h2>{t("Níveis")}</h2>
        </CardTitle>
        <Button size="sm" onClick={() => setEditing("new")} disabled={editing === "new"}>
          <Plus aria-hidden="true" />
          {t("Novo nível")}
        </Button>
      </CardHeader>
      <CardContent className="grid gap-4">
        <p className="text-sm text-muted-foreground">
          {t("O aluno vê os níveis por esta ordem, depois do questionário de diagnóstico.")}
        </p>
        {editing ? (
          <LevelForm
            key={editing === "new" ? "new" : editing.id}
            resourceId={resource.id}
            level={editing === "new" ? undefined : editing}
            onDone={(text) => {
              setEditing(null)
              setFeedback({ text, error: false })
            }}
            onCancel={() => setEditing(null)}
          />
        ) : null}
        <Feedback message={feedback.text} error={feedback.error} />
        {levels.length === 0 ? (
          <p>
            {t("Este recurso ainda não tem níveis. Sem níveis, o aluno vê a gravação do recurso.")}
          </p>
        ) : (
          <ol className="grid gap-2">
            {levels.map((level, index) => {
              const title =
                level.translations.pt?.title ?? t("Nível {position}", { position: level.position })
              return (
                <li
                  key={level.id}
                  className="flex flex-wrap items-center gap-x-3 gap-y-2 rounded-md border p-3"
                >
                  <span className="flex size-7 shrink-0 items-center justify-center rounded-full bg-secondary text-sm font-semibold text-secondary-foreground">
                    {index + 1}
                  </span>
                  <span className="min-w-0 flex-1 basis-40 font-medium break-words">{title}</span>
                  <StatusBadge status={level.status} />
                  <div className="flex gap-1">
                    <Button
                      variant="ghost"
                      size="icon-sm"
                      disabled={index === 0 || busy}
                      onClick={() => swap(index, -1)}
                    >
                      <ArrowUp aria-hidden="true" />
                      <span className="sr-only">{t("Subir {name}", { name: title })}</span>
                    </Button>
                    <Button
                      variant="ghost"
                      size="icon-sm"
                      disabled={index === levels.length - 1 || busy}
                      onClick={() => swap(index, 1)}
                    >
                      <ArrowDown aria-hidden="true" />
                      <span className="sr-only">{t("Descer {name}", { name: title })}</span>
                    </Button>
                    <Button variant="ghost" size="sm" onClick={() => setEditing(level)}>
                      <Pencil aria-hidden="true" />
                      {t("Editar")}
                      <span className="sr-only"> {title}</span>
                    </Button>
                    <ConfirmDialog
                      title={t("Remover «{name}»?", { name: title })}
                      description={
                        resource.enrollment_count > 0
                          ? t(
                              "Este recurso já tem inscrições: não é possível remover níveis. Arquiva o nível em vez disso.",
                            )
                          : t("O nível e os seus materiais vão ser apagados.")
                      }
                      onConfirm={() =>
                        remove.mutate(level.id, {
                          onSuccess: () =>
                            setFeedback({
                              text: t("«{name}» foi removido.", { name: title }),
                              error: false,
                            }),
                          onError,
                        })
                      }
                      trigger={
                        <Button variant="ghost" size="sm" className="text-destructive">
                          <Trash2 aria-hidden="true" />
                          {t("Remover")}
                          <span className="sr-only"> {title}</span>
                        </Button>
                      }
                    />
                  </div>
                </li>
              )
            })}
          </ol>
        )}
      </CardContent>
    </Card>
  )
}

function LevelForm({
  resourceId,
  level,
  onDone,
  onCancel,
}: {
  resourceId: number
  level?: Level
  onDone: (message: string) => void
  onCancel: () => void
}) {
  const form = useAdminForm(levelFormSchema, levelToForm(level), "nivel")
  const { t } = useI18n()
  const save = useSaveLevel(resourceId)

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const values = form.validate()
    if (!values) return
    save.mutate(
      { values, id: level?.id },
      {
        onSuccess: () =>
          onDone(
            level
              ? t("«{name}» foi guardado.", { name: values.title_pt })
              : t("«{name}» foi acrescentado.", { name: values.title_pt }),
          ),
        onError: form.fail,
      },
    )
  }

  return (
    <form
      onSubmit={submit}
      noValidate
      className="grid gap-4 rounded-lg border bg-muted/40 p-4"
      aria-label={level ? t("Editar nível") : t("Novo nível")}
    >
      <fieldset disabled={save.isPending} className="grid min-w-0 gap-4">
        <legend className="font-semibold">{level ? t("Editar nível") : t("Novo nível")}</legend>
        <div className="grid gap-4 lg:grid-cols-2">
          <LanguageGroup language="pt">
            <TextField label="Título" {...form.field("title_pt")} />
            <TextAreaField label="Descrição" {...form.field("description_pt")} />
          </LanguageGroup>
          <LanguageGroup language="en">
            <TextField label="Title" {...form.field("title_en")} />
            <TextAreaField label="Description" {...form.field("description_en")} />
          </LanguageGroup>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <TextField type="url" label="Vídeo do nível" {...form.field("video_url")} />
          <SelectField label="Estado" options={STATUSES} {...form.field("status")} />
        </div>
      </fieldset>
      <Feedback message={form.message.text} error={form.message.error} />
      <div className="flex flex-wrap gap-2">
        <Button type="submit" size="sm" disabled={save.isPending}>
          {save.isPending ? t("A guardar…") : level ? t("Guardar nível") : t("Acrescentar nível")}
        </Button>
        <Button type="button" size="sm" variant="outline" onClick={onCancel}>
          {t("Cancelar")}
        </Button>
      </div>
    </form>
  )
}

// --- Materiais de apoio -------------------------------------------------------------------

function MaterialsSection({ resource }: { resource: Resource }) {
  const add = useAddMaterial(resource.id)
  const { t, tr } = useI18n()
  const remove = useRemoveMaterial()
  const [feedback, setFeedback] = useState({ text: "", error: false })
  const form = useAdminForm(
    materialFormSchema,
    { title: "", file_url: "", language: "pt", level_id: "" },
    "material",
  )

  const levelName = (id: number | null) => {
    if (id === null) return t("Todo o recurso")
    const level = resource.levels.find((item) => item.id === id)
    return level?.translations.pt?.title ?? t("Nível")
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const values = form.validate()
    if (!values) return
    add.mutate(values, {
      onSuccess: () => {
        form.setValues({ title: "", file_url: "", language: values.language, level_id: "" })
        setFeedback({ text: t("«{name}» foi acrescentado.", { name: values.title }), error: false })
      },
      onError: form.fail,
    })
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">
          <h2>{t("Materiais de apoio")}</h2>
        </CardTitle>
      </CardHeader>
      <CardContent className="grid gap-5">
        <p className="text-sm text-muted-foreground">
          {t("Só os alunos inscritos, depois do diagnóstico, acedem aos materiais.")}
        </p>
        <Feedback message={feedback.text} error={feedback.error} />
        {resource.materials.length === 0 ? (
          <p>{t("Ainda não há materiais.")}</p>
        ) : (
          <ul className="grid gap-2">
            {resource.materials.map((material) => (
              <li
                key={material.id}
                className="flex flex-wrap items-center gap-x-3 gap-y-1 rounded-md border p-3"
              >
                <FileText className="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
                <div className="min-w-0 flex-1 basis-56">
                  <p className="font-medium break-words">{material.title}</p>
                  <p className="text-sm break-all text-muted-foreground">
                    {levelName(material.level_id)} · {material.language.toUpperCase()} ·{" "}
                    {material.file_url}
                  </p>
                </div>
                <ConfirmDialog
                  title={t("Remover «{name}»?", { name: material.title })}
                  description={t("O material deixa de estar disponível para os alunos.")}
                  onConfirm={() =>
                    remove.mutate(material.id, {
                      onSuccess: () =>
                        setFeedback({
                          text: t("«{name}» foi removido.", { name: material.title }),
                          error: false,
                        }),
                      onError: (error) =>
                        setFeedback({
                          text:
                            error instanceof ApiError
                              ? tr(error.message)
                              : t("Não foi possível remover."),
                          error: true,
                        }),
                    })
                  }
                  trigger={
                    <Button variant="ghost" size="sm" className="text-destructive">
                      <Trash2 aria-hidden="true" />
                      {t("Remover")}
                      <span className="sr-only"> {material.title}</span>
                    </Button>
                  }
                />
              </li>
            ))}
          </ul>
        )}
        <form
          onSubmit={submit}
          noValidate
          aria-label={t("Acrescentar material")}
          className="grid gap-4 rounded-lg border bg-muted/40 p-4"
        >
          <fieldset disabled={add.isPending} className="grid min-w-0 gap-4 sm:grid-cols-2">
            <legend className="font-semibold">{t("Acrescentar material")}</legend>
            <TextField label="Título" {...form.field("title")} />
            <TextField
              type="url"
              label="Endereço do ficheiro"
              placeholder={t("https://… ou /uploads/…")}
              {...form.field("file_url")}
            />
            <SelectField
              label="Nível"
              options={[
                { value: "", label: t("Todo o recurso") },
                ...resource.levels.map((level) => ({
                  value: String(level.id),
                  label:
                    level.translations.pt?.title ??
                    t("Nível {position}", { position: level.position }),
                })),
              ]}
              {...form.field("level_id")}
            />
            <SelectField
              label="Idioma"
              options={[
                { value: "pt", label: "Português" },
                { value: "en", label: "English" },
              ]}
              {...form.field("language")}
            />
          </fieldset>
          <Feedback message={form.message.text} error={form.message.error} />
          <div>
            <Button type="submit" size="sm" disabled={add.isPending}>
              {add.isPending ? t("A acrescentar…") : t("Acrescentar material")}
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  )
}

// --- Questionários (US_C002) ---------------------------------------------------------------

/**
 * Ligação para os questionários, com o estado de cada um. Um recurso pode ser publicado sem
 * questionários, mas o editor avisa: sem eles, o aluno não faz o diagnóstico nem o final.
 */
function QuestionnairesLink({ resource }: { resource: Resource }) {
  const { t } = useI18n()
  const questionnaires = useQuestionnaires(resource.id)
  const missing = QUESTIONNAIRE_TYPES.filter(
    (type) =>
      !questionnaires.data?.some((item) => item.type === type.value && item.status === "published"),
  )
  return (
    <Card>
      <CardHeader className="flex flex-wrap items-center justify-between gap-3">
        <CardTitle className="text-lg">
          <h2>{t("Questionários")}</h2>
        </CardTitle>
        <Button size="sm" asChild>
          <Link href={`/admin/recursos/questionarios?id=${resource.id}`}>
            <ClipboardList aria-hidden="true" />
            {t("Gerir questionários")}
          </Link>
        </Button>
      </CardHeader>
      <CardContent className="grid gap-3">
        <p className="text-sm text-muted-foreground">
          {t("O diagnóstico, antes do conteúdo, e o final, depois do conteúdo.")}
        </p>
        {questionnaires.data ? (
          <ul className="grid gap-1 text-sm">
            {QUESTIONNAIRE_TYPES.map((type) => {
              const item = questionnaires.data.find((entry) => entry.type === type.value)
              return (
                <li key={type.value} className="flex flex-wrap items-center gap-2">
                  <span className="font-medium">{t(type.short)}:</span>
                  {item ? (
                    <StatusBadge status={item.status} />
                  ) : (
                    <span>{t("ainda não existe")}</span>
                  )}
                </li>
              )
            })}
          </ul>
        ) : null}
        {questionnaires.data && missing.length > 0 ? (
          <Alert variant="warning" role="note">
            <AlertTitle>
              {missing.length === 2
                ? t("Faltam os questionários publicados")
                : missing[0].value === "diagnostic"
                  ? t("Falta o questionário de diagnóstico publicado")
                  : t("Falta o questionário final publicado")}
            </AlertTitle>
            <AlertDescription>
              <p>
                {resource.status === "published"
                  ? t(
                      "O recurso já está publicado: os alunos inscritos não vão conseguir medir o que aprenderam até os dois questionários estarem publicados.",
                    )
                  : t("Publica os dois questionários antes de publicar o recurso.")}
              </p>
            </AlertDescription>
          </Alert>
        ) : null}
      </CardContent>
    </Card>
  )
}
