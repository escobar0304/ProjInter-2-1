"use client"

import {
  Archive,
  ArrowDown,
  ArrowLeft,
  ArrowUp,
  Circle,
  CircleAlert,
  CircleCheck,
  Eye,
  FilePen,
  Lock,
  Pencil,
  Plus,
  Send,
  Trash2,
} from "lucide-react"
import Link from "next/link"
import { useSearchParams } from "next/navigation"
import { Tabs } from "radix-ui"
import { useState, type FormEvent, type ReactNode } from "react"

import { AdminHeading } from "@/components/admin/admin-shell"
import { ConfirmDialog } from "@/components/admin/confirm-dialog"
import {
  Feedback,
  LanguageGroup,
  SelectField,
  TextAreaField,
  TextField,
} from "@/components/admin/fields"
import { QuestionForm, focusLater } from "@/components/admin/question-form"
import { QuestionnairePreview } from "@/components/admin/questionnaire-preview"
import { StatusBadge } from "@/components/admin/status-badge"
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { useAdminResource } from "@/hooks/use-admin"
import { useAdminForm } from "@/hooks/use-admin-form"
import { useI18n } from "@/hooks/use-i18n"
import {
  useMoveQuestion,
  useQuestionnaires,
  useRemoveQuestion,
  useRemoveQuestionnaire,
  useSaveQuestionnaire,
  useSetQuestionnaireStatus,
} from "@/hooks/use-questionnaires"
import type { Resource } from "@/lib/admin"
import { ApiError } from "@/lib/api"
import {
  MAX_ATTEMPTS,
  QUESTIONNAIRE_TYPES,
  englishCoverage,
  questionnaireFormSchema,
  questionnaireToForm,
  type Question,
  type Questionnaire,
  type QuestionnaireType,
} from "@/lib/questionnaires"

/**
 * Questionários de diagnóstico e final de um recurso (US_C002; UC39, RF29). O id do recurso
 * vem em ?id= (export estático, sem rotas dinâmicas).
 */
export function QuestionnairesAdmin() {
  const raw = useSearchParams().get("id")
  const id = raw && /^\d+$/.test(raw) ? Number(raw) : null
  const { t } = useI18n()
  const resource = useAdminResource(id)

  if (id !== null && resource.isPending) return <p role="status">{t("A carregar o recurso…")}</p>
  if (id === null || !resource.data) {
    const notFound =
      id === null || (resource.error instanceof ApiError && resource.error.status === 404)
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
  return <ResourceQuestionnaires resource={resource.data} />
}

function ResourceQuestionnaires({ resource }: { resource: Resource }) {
  const { t } = useI18n()
  const questionnaires = useQuestionnaires(resource.id)
  const name = resource.translations.pt?.name ?? t("Recurso")

  return (
    <>
      <Button variant="ghost" size="sm" asChild className="mb-3 -ml-2">
        <Link href={`/admin/recursos/editar?id=${resource.id}`}>
          <ArrowLeft aria-hidden="true" />
          {t("Voltar ao recurso")}
        </Link>
      </Button>
      <AdminHeading title={t("Questionários")} description={name} />
      {questionnaires.isPending ? (
        <p role="status">{t("A carregar os questionários…")}</p>
      ) : !questionnaires.data ? (
        <div role="alert" className="grid justify-items-start gap-3">
          <p>{t("Não foi possível carregar os questionários.")}</p>
          <Button variant="outline" onClick={() => questionnaires.refetch()}>
            {t("Tentar novamente")}
          </Button>
        </div>
      ) : (
        <Tabs.Root defaultValue={QUESTIONNAIRE_TYPES[0].value} className="grid gap-6">
          <Tabs.List
            aria-label={t("Questionários")}
            className="flex w-full gap-1 rounded-lg bg-muted p-1"
          >
            {QUESTIONNAIRE_TYPES.map((type) => {
              const found = questionnaires.data.find((item) => item.type === type.value)
              return (
                <Tabs.Trigger
                  key={type.value}
                  value={type.value}
                  className="flex flex-1 flex-wrap items-center justify-center gap-x-2 gap-y-1 rounded-md px-3 py-2 text-sm font-medium text-muted-foreground data-[state=active]:bg-card data-[state=active]:text-foreground data-[state=active]:shadow-sm"
                >
                  {t(type.short)}
                  {found ? (
                    <StatusBadge status={found.status} />
                  ) : (
                    <span className="text-xs font-normal">{t("por criar")}</span>
                  )}
                </Tabs.Trigger>
              )
            })}
          </Tabs.List>
          {QUESTIONNAIRE_TYPES.map((type) => (
            // forceMount: mudar de separador não perde o que está a ser escrito no outro.
            <Tabs.Content
              key={type.value}
              value={type.value}
              forceMount
              className="data-[state=inactive]:hidden"
            >
              <QuestionnaireSection
                resource={resource}
                type={type}
                questionnaire={questionnaires.data.find((item) => item.type === type.value)}
              />
            </Tabs.Content>
          ))}
        </Tabs.Root>
      )}
    </>
  )
}

// --- Um questionário --------------------------------------------------------------------

type Message = { text: string; error: boolean }
const noMessage: Message = { text: "", error: false }

/** Id de um elemento do cartão do questionário, para lhe dar o foco. */
const cardElement = (type: QuestionnaireType["value"], name: string) =>
  `questionario-${type}-${name}`

function QuestionnaireSection({
  resource,
  type,
  questionnaire,
}: {
  resource: Resource
  type: QuestionnaireType
  questionnaire?: Questionnaire
}) {
  const { t } = useI18n()
  const [view, setView] = useState<"questions" | "details" | "preview">("questions")
  const [message, setMessage] = useState(noMessage)

  function open(next: "details" | "preview") {
    setMessage(noMessage)
    setView(next)
    focusLater(cardElement(type.value, next === "details" ? "title_pt" : "voltar"))
  }

  function close(focus: string) {
    setView("questions")
    focusLater(focus)
  }

  /** O questionário foi criado ou apagado por outra pessoa: o formulário deixa de servir. */
  function onOutdated(text: string) {
    setMessage({ text, error: true })
    setView("questions")
  }

  if (!questionnaire) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="text-lg">
            <h2>{t(type.label)}</h2>
          </CardTitle>
        </CardHeader>
        <CardContent className="grid gap-4">
          <p className="text-muted-foreground">{t(type.help)}</p>
          <Feedback message={message.text} error={message.error} />
          {view === "details" ? (
            <DetailsForm
              resource={resource}
              type={type}
              onDone={(saved) => {
                setMessage({
                  text: t("Questionário criado. Acrescenta agora as perguntas."),
                  error: false,
                })
                close(newQuestionElement(saved.id))
              }}
              onOutdated={onOutdated}
              onCancel={() => close(cardElement(type.value, "criar"))}
            />
          ) : (
            <div>
              <Button id={cardElement(type.value, "criar")} onClick={() => open("details")}>
                <Plus aria-hidden="true" />
                {t("Criar questionário")}
                <span className="sr-only">: {t(type.short)}</span>
              </Button>
            </div>
          )}
        </CardContent>
      </Card>
    )
  }

  const previewing = view === "preview" && questionnaire.questions.length > 0

  return (
    <>
      {previewing ? (
        <QuestionnairePreview
          resource={resource}
          questionnaire={questionnaire}
          backId={cardElement(type.value, "voltar")}
          onClose={() => close(cardElement(type.value, "pre-visualizar"))}
        />
      ) : null}
      {/* Fica montado durante a pré-visualização, para não perder uma pergunta por guardar. */}
      <div className={previewing ? "hidden" : "grid gap-6"}>
        <Card>
          <CardHeader className="flex flex-wrap items-start justify-between gap-3">
            <CardTitle className="min-w-0 text-lg leading-snug break-words">
              <h2>{questionnaire.translations.pt?.title ?? t(type.label)}</h2>
            </CardTitle>
            <StatusBadge status={questionnaire.status} />
          </CardHeader>
          <CardContent className="grid gap-4">
            {view === "details" ? (
              <DetailsForm
                resource={resource}
                type={type}
                questionnaire={questionnaire}
                onDone={() => {
                  setMessage({ text: t("Alterações guardadas."), error: false })
                  close(cardElement(type.value, "editar"))
                }}
                onOutdated={onOutdated}
                onCancel={() => close(cardElement(type.value, "editar"))}
              />
            ) : (
              <>
                <Summary type={type} questionnaire={questionnaire} />
                <Feedback message={message.text} error={message.error} />
                <Actions
                  type={type}
                  questionnaire={questionnaire}
                  onMessage={setMessage}
                  onEdit={() => open("details")}
                  onPreview={() => open("preview")}
                />
              </>
            )}
          </CardContent>
        </Card>
        <QuestionsSection
          key={questionnaire.id}
          questionnaire={questionnaire}
          onCardMessage={setMessage}
        />
      </div>
    </>
  )
}

function Summary({
  type,
  questionnaire,
}: {
  type: QuestionnaireType
  questionnaire: Questionnaire
}) {
  const { t, tr } = useI18n()
  const { questions, attempt_count: attempts, max_attempts: max } = questionnaire
  const facts = [
    questions.length === 1 ? t("1 pergunta") : t("{count} perguntas", { count: questions.length }),
    max === 1 ? t("1 tentativa por aluno") : t("até {count} tentativas por aluno", { count: max }),
    ...(questionnaire.translations.en ? [] : [t("Sem tradução em inglês")]),
  ]
  return (
    <>
      <div className="grid gap-1">
        <p className="whitespace-pre-line text-muted-foreground">
          {questionnaire.translations.pt?.description ?? t(type.help)}
        </p>
        <p className="text-sm">{facts.join(" · ")}</p>
      </div>
      {attempts > 0 ? (
        <Alert variant="info" role="note">
          <Lock aria-hidden="true" />
          <AlertTitle>
            {attempts === 1
              ? t("Já há 1 tentativa registada")
              : t("Já há {count} tentativas registadas", { count: attempts })}
          </AlertTitle>
          <AlertDescription>
            <p>
              {t(
                "A ordem das perguntas, as opções e as respostas corretas ficaram bloqueadas, para os resultados continuarem comparáveis. Podes corrigir os textos das perguntas, mudar os dados do questionário ou arquivá-lo.",
              )}
            </p>
          </AlertDescription>
        </Alert>
      ) : questionnaire.publish_issues.length > 0 ? (
        <Alert variant="warning" role="note">
          <CircleAlert aria-hidden="true" />
          <AlertTitle>{t("Antes de publicar")}</AlertTitle>
          <AlertDescription>
            <ul className="list-disc pl-4">
              {questionnaire.publish_issues.map((issue) => (
                <li key={issue.field}>{tr(issue.message)}</li>
              ))}
            </ul>
          </AlertDescription>
        </Alert>
      ) : null}
    </>
  )
}

function Actions({
  type,
  questionnaire,
  onMessage,
  onEdit,
  onPreview,
}: {
  type: QuestionnaireType
  questionnaire: Questionnaire
  onMessage: (message: Message) => void
  onEdit: () => void
  onPreview: () => void
}) {
  const { t, tr } = useI18n()
  const setStatus = useSetQuestionnaireStatus(questionnaire.training_resource_id)
  const remove = useRemoveQuestionnaire(questionnaire.training_resource_id)
  const busy = setStatus.isPending || remove.isPending
  const { id, status, questions, publish_issues: issues } = questionnaire
  const name = questionnaire.translations.pt?.title ?? t(type.label)

  function onError(error: unknown) {
    onMessage({
      text:
        error instanceof ApiError
          ? tr(error.message)
          : t("Não foi possível guardar. Tenta novamente."),
      error: true,
    })
  }

  function change(next: Questionnaire["status"], text: string) {
    setStatus.mutate(
      { id, status: next },
      {
        onSuccess: () => onMessage({ text, error: false }),
        onError,
        onSettled: () => focusLater(cardElement(type.value, "editar")),
      },
    )
  }

  /** Falta alguma coisa: diz o quê e leva o foco para a pergunta em causa. */
  function showIssue() {
    const [first] = issues
    onMessage({ text: tr(first.message), error: true })
    focusLater(first.question_id ? questionElement(first.question_id) : newQuestionElement(id))
  }

  const publishButton = (
    <Button size="sm" disabled={busy} onClick={issues.length > 0 ? showIssue : undefined}>
      <Send aria-hidden="true" />
      {t("Publicar")}
    </Button>
  )

  return (
    <div className="flex flex-wrap gap-2">
      {status === "published" ? null : issues.length > 0 ? (
        publishButton
      ) : (
        <ConfirmDialog
          title={t("Publicar «{name}»?", { name })}
          description={t(
            "O questionário fica disponível para os alunos inscritos. Depois da primeira resposta, as perguntas deixam de poder ser alteradas.",
          )}
          confirmLabel={t("Publicar")}
          destructive={false}
          onConfirm={() => change("published", t("Questionário publicado."))}
          trigger={publishButton}
        />
      )}
      <Button
        id={cardElement(type.value, "pre-visualizar")}
        size="sm"
        variant="outline"
        disabled={questions.length === 0}
        onClick={onPreview}
      >
        <Eye aria-hidden="true" />
        {t("Pré-visualizar")}
      </Button>
      <Button id={cardElement(type.value, "editar")} size="sm" variant="outline" onClick={onEdit}>
        <Pencil aria-hidden="true" />
        {t("Editar dados")}
      </Button>
      {status === "draft" ? null : (
        <ConfirmDialog
          title={t("Passar «{name}» a rascunho?", { name })}
          description={t("Os alunos não o veem até voltares a publicar.")}
          confirmLabel={t("Passar a rascunho")}
          destructive={false}
          onConfirm={() => change("draft", t("O questionário voltou a rascunho."))}
          trigger={
            <Button size="sm" variant="outline" disabled={busy}>
              <FilePen aria-hidden="true" />
              {t("Passar a rascunho")}
            </Button>
          }
        />
      )}
      {status === "archived" ? null : (
        <ConfirmDialog
          title={t("Arquivar «{name}»?", { name })}
          description={t(
            "Os alunos deixam de poder responder. Os resultados já registados mantêm-se.",
          )}
          confirmLabel={t("Arquivar")}
          destructive={false}
          onConfirm={() => change("archived", t("Questionário arquivado."))}
          trigger={
            <Button size="sm" variant="outline" disabled={busy}>
              <Archive aria-hidden="true" />
              {t("Arquivar")}
            </Button>
          }
        />
      )}
      {questionnaire.attempt_count > 0 ? null : (
        <ConfirmDialog
          title={t("Apagar «{name}»?", { name })}
          description={t(
            "O questionário, as perguntas e as opções vão ser apagados. Não é possível desfazer.",
          )}
          confirmLabel={t("Apagar")}
          onConfirm={() =>
            remove.mutate(id, {
              onSuccess: () => {
                onMessage({ text: t("Questionário apagado."), error: false })
                focusLater(cardElement(type.value, "criar"))
              },
              onError,
            })
          }
          trigger={
            <Button size="sm" variant="ghost" className="text-destructive" disabled={busy}>
              <Trash2 aria-hidden="true" />
              {t("Apagar")}
            </Button>
          }
        />
      )}
    </div>
  )
}

function DetailsForm({
  resource,
  type,
  questionnaire,
  onDone,
  onOutdated,
  onCancel,
}: {
  resource: Resource
  type: QuestionnaireType
  questionnaire?: Questionnaire
  onDone: (saved: Questionnaire) => void
  /** A API recusou porque o questionário já foi criado, ou apagado, por outra pessoa. */
  onOutdated: (message: string) => void
  onCancel: () => void
}) {
  const { t } = useI18n()
  const save = useSaveQuestionnaire(resource.id, type.value)
  const form = useAdminForm(
    questionnaireFormSchema,
    questionnaireToForm(questionnaire),
    `questionario-${type.value}`,
  )

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const values = form.validate()
    if (!values) return
    save.mutate(
      { values, id: questionnaire?.id },
      {
        onSuccess: onDone,
        onError: (error) => {
          const outdated =
            error instanceof ApiError &&
            (error.status === 404 || error.code === "questionnaire_exists")
          if (outdated) onOutdated(error.message)
          else form.fail(error)
        },
      },
    )
  }

  return (
    <form onSubmit={submit} noValidate className="grid gap-4" aria-label={t(type.label)}>
      <fieldset disabled={save.isPending} className="grid min-w-0 gap-4">
        <legend className="sr-only">{t("Dados do questionário")}</legend>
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
        <SelectField
          label="Máximo de tentativas"
          className="sm:max-w-xs"
          options={Array.from({ length: MAX_ATTEMPTS }, (_, index) => {
            const value = String(index + 1)
            return { value, label: value }
          })}
          help={t(
            "Quantas vezes cada aluno pode responder. Para medir a evolução conta a primeira.",
          )}
          {...form.field("max_attempts")}
        />
      </fieldset>
      <Feedback message={form.message.text} error={form.message.error} />
      <div className="flex flex-wrap gap-2">
        <Button type="submit" size="sm" disabled={save.isPending}>
          {save.isPending
            ? t("A guardar…")
            : questionnaire
              ? t("Guardar alterações")
              : t("Criar questionário")}
        </Button>
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={save.isPending}
          onClick={onCancel}
        >
          {t("Cancelar")}
        </Button>
      </div>
    </form>
  )
}

// --- Perguntas --------------------------------------------------------------------------

const questionElement = (questionId: number) => `pergunta-${questionId}`
const newQuestionElement = (questionnaireId: number) => `pergunta-nova-${questionnaireId}`

function QuestionsSection({
  questionnaire,
  onCardMessage,
}: {
  questionnaire: Questionnaire
  /** Mensagem do cartão do questionário, por cima das perguntas. */
  onCardMessage: (message: Message) => void
}) {
  const { t, tr } = useI18n()
  const [target, setTarget] = useState<number | "new" | null>(null)
  const [message, setMessage] = useState(noMessage)
  const move = useMoveQuestion(questionnaire.training_resource_id)
  const remove = useRemoveQuestion(questionnaire.training_resource_id)
  const { questions, publish_issues: issues } = questionnaire
  const locked = questionnaire.attempt_count > 0
  // Se a pergunta em edição foi apagada entretanto, já não há nada em edição.
  const editing = target === "new" || questions.some((item) => item.id === target) ? target : null
  const busy = move.isPending || remove.isPending || editing !== null

  function onError(error: unknown) {
    setMessage({
      text:
        error instanceof ApiError
          ? tr(error.message)
          : t("Não foi possível guardar. Tenta novamente."),
      error: true,
    })
  }

  /** Antes de cada ação: o que as mensagens anteriores dizem pode deixar de ser verdade. */
  function clearMessages() {
    setMessage(noMessage)
    onCardMessage(noMessage)
  }

  function open(next: number | "new") {
    clearMessages()
    setTarget(next)
  }

  function close(focus: string) {
    setTarget(null)
    focusLater(focus)
  }

  function form(question?: Question) {
    const back = question ? questionElement(question.id) : newQuestionElement(questionnaire.id)
    return (
      <QuestionForm
        questionnaire={questionnaire}
        question={question}
        textsOnly={locked}
        onDone={() => {
          setMessage({
            text: locked
              ? t("Textos corrigidos.")
              : question
                ? t("Pergunta guardada.")
                : t("Pergunta acrescentada."),
            error: false,
          })
          close(back)
        }}
        onLocked={(text) => {
          setMessage({ text: tr(text), error: true })
          setTarget(null)
        }}
        onMissing={(text) => {
          // Numa pergunta nova, o que falta é o questionário, e este cartão vai desaparecer.
          const show = question ? setMessage : onCardMessage
          show({ text: tr(text), error: true })
          close(newQuestionElement(questionnaire.id))
        }}
        onCancel={() => close(back)}
      />
    )
  }

  function moveBy(question: Question, offset: -1 | 1) {
    clearMessages()
    move.mutate(
      { id: question.id, position: question.position + offset },
      {
        onSuccess: () => setMessage({ text: t("Ordem das perguntas atualizada."), error: false }),
        onError,
        onSettled: () => focusLater(questionElement(question.id)),
      },
    )
  }

  function removeOne(question: Question) {
    clearMessages()
    remove.mutate(question.id, {
      onSuccess: () => setMessage({ text: t("Pergunta apagada."), error: false }),
      onError,
      onSettled: () => focusLater(newQuestionElement(questionnaire.id)),
    })
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-lg">
          <h2>{t("Perguntas")}</h2>
        </CardTitle>
      </CardHeader>
      <CardContent className="grid gap-4">
        {questions.length === 0 ? (
          <p>{t("Este questionário ainda não tem perguntas.")}</p>
        ) : (
          <ol className="grid gap-3">
            {questions.map((question, index) => (
              <li key={question.id}>
                {editing === question.id ? (
                  form(question)
                ) : (
                  <QuestionItem
                    question={question}
                    issue={issues.find((item) => item.question_id === question.id)?.message}
                    actions={
                      locked ? (
                        <Button
                          variant="ghost"
                          size="sm"
                          disabled={busy}
                          onClick={() => open(question.id)}
                        >
                          <Pencil aria-hidden="true" />
                          {t("Corrigir textos")}
                          <span className="sr-only">
                            {" "}
                            {t("Pergunta {n}", { n: question.position })}
                          </span>
                        </Button>
                      ) : (
                        <>
                          <Button
                            variant="ghost"
                            size="icon-sm"
                            disabled={index === 0 || busy}
                            onClick={() => moveBy(question, -1)}
                          >
                            <ArrowUp aria-hidden="true" />
                            <span className="sr-only">
                              {t("Subir a pergunta {n}", { n: question.position })}
                            </span>
                          </Button>
                          <Button
                            variant="ghost"
                            size="icon-sm"
                            disabled={index === questions.length - 1 || busy}
                            onClick={() => moveBy(question, 1)}
                          >
                            <ArrowDown aria-hidden="true" />
                            <span className="sr-only">
                              {t("Descer a pergunta {n}", { n: question.position })}
                            </span>
                          </Button>
                          <Button
                            variant="ghost"
                            size="sm"
                            disabled={busy}
                            onClick={() => open(question.id)}
                          >
                            <Pencil aria-hidden="true" />
                            {t("Editar")}
                            <span className="sr-only">
                              {" "}
                              {t("Pergunta {n}", { n: question.position })}
                            </span>
                          </Button>
                          <ConfirmDialog
                            title={t("Apagar a pergunta {n}?", { n: question.position })}
                            description={t("A pergunta e as suas opções vão ser apagadas.")}
                            confirmLabel={t("Apagar")}
                            onConfirm={() => removeOne(question)}
                            trigger={
                              <Button
                                variant="ghost"
                                size="sm"
                                className="text-destructive"
                                disabled={busy}
                              >
                                <Trash2 aria-hidden="true" />
                                {t("Apagar")}
                                <span className="sr-only">
                                  {" "}
                                  {t("Pergunta {n}", { n: question.position })}
                                </span>
                              </Button>
                            }
                          />
                        </>
                      )
                    }
                  />
                )}
              </li>
            ))}
          </ol>
        )}
        <Feedback message={message.text} error={message.error} />
        {locked ? null : editing === "new" ? (
          form()
        ) : (
          <div>
            <Button
              id={newQuestionElement(questionnaire.id)}
              size="sm"
              disabled={busy}
              onClick={() => open("new")}
            >
              <Plus aria-hidden="true" />
              {t("Pergunta nova")}
            </Button>
          </div>
        )}
      </CardContent>
    </Card>
  )
}

function QuestionItem({
  question,
  issue,
  actions,
}: {
  question: Question
  issue?: string
  actions: ReactNode
}) {
  const { t, tr } = useI18n()
  const english = englishCoverage(question)
  return (
    <div
      id={questionElement(question.id)}
      tabIndex={-1}
      role="group"
      aria-label={t("Pergunta {n}", { n: question.position })}
      className="grid scroll-mt-20 gap-3 rounded-md border p-4"
    >
      <div className="flex items-start gap-3">
        <span className="flex size-7 shrink-0 items-center justify-center rounded-full bg-secondary text-sm font-semibold text-secondary-foreground">
          {question.position}
        </span>
        <p className="min-w-0 flex-1 pt-0.5 font-medium break-words whitespace-pre-line">
          {question.translations.pt?.statement}
        </p>
      </div>
      <ul className="grid gap-1.5 sm:pl-10">
        {question.options.map((option) => (
          <li key={option.id} className="flex items-start gap-2 text-sm">
            {option.is_correct ? (
              <CircleCheck className="mt-0.5 size-4 shrink-0 text-success" aria-hidden="true" />
            ) : (
              <Circle className="mt-0.5 size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
            )}
            <span className="min-w-0 break-words">
              {option.translations.pt?.text}
              {option.is_correct ? (
                <strong className="ml-2 font-semibold text-success">{t("Correta")}</strong>
              ) : null}
            </span>
          </li>
        ))}
      </ul>
      {issue ? (
        <p className="flex items-start gap-1.5 text-sm text-warning sm:pl-10">
          <CircleAlert className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          {tr(issue)}
        </p>
      ) : null}
      <div className="flex flex-wrap items-center justify-between gap-2 sm:pl-10">
        <span className="text-sm text-muted-foreground">
          {english === "complete"
            ? t("Com tradução em inglês")
            : english === "partial"
              ? t("Tradução em inglês incompleta")
              : t("Sem tradução em inglês")}
        </span>
        <div className="flex flex-wrap gap-1">{actions}</div>
      </div>
    </div>
  )
}
