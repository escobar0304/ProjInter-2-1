import { z } from "zod"

import { formFieldFromApi } from "@/lib/admin"
import { ApiError, apiFetch } from "@/lib/api"
import { msg } from "@/lib/i18n"

/**
 * Questionários de diagnóstico e final de cada recurso (US_C002; UC39, RF29). Endpoints em
 * /api/v1/admin, com a permissão questionnaire.manage.
 *
 * Os textos seguem o resto do backoffice: por idioma, com o português obrigatório. As opções
 * de resposta gravam-se com a sua pergunta. As regras de publicação e o bloqueio com
 * tentativas são da API; `publish_issues` diz o que falta para publicar.
 */

export const QUESTIONNAIRE_TYPES = [
  {
    value: "diagnostic",
    label: msg("Questionário de diagnóstico"),
    short: msg("Diagnóstico"),
    help: msg("O aluno responde antes de ver o conteúdo. Mede o que já sabe."),
  },
  {
    value: "final",
    label: msg("Questionário final"),
    short: msg("Final"),
    help: msg("O aluno responde depois de ver o conteúdo. Mede o que aprendeu."),
  },
] as const

export type QuestionnaireType = (typeof QUESTIONNAIRE_TYPES)[number]

export const MAX_OPTIONS = 10
export const MAX_ATTEMPTS = 10

const id = z.number().int().positive()

const optionSchema = z.object({
  id,
  position: z.number().int(),
  is_correct: z.boolean(),
  translations: z.object({
    pt: z.object({ text: z.string() }).optional(),
    en: z.object({ text: z.string() }).optional(),
  }),
})

const questionSchema = z.object({
  id,
  position: z.number().int(),
  translations: z.object({
    pt: z.object({ statement: z.string() }).optional(),
    en: z.object({ statement: z.string() }).optional(),
  }),
  options: z.array(optionSchema),
})

const questionnaireTextSchema = z.object({ title: z.string(), description: z.string().nullable() })

export const questionnaireSchema = z.object({
  id,
  training_resource_id: id,
  type: z.enum(["diagnostic", "final"]),
  status: z.enum(["draft", "published", "archived"]),
  max_attempts: z.number().int(),
  translations: z.object({
    pt: questionnaireTextSchema.optional(),
    en: questionnaireTextSchema.optional(),
  }),
  questions: z.array(questionSchema),
  attempt_count: z.number().int(),
  publish_issues: z.array(
    z.object({
      code: z.string(),
      message: z.string(),
      field: z.string(),
      question_id: id.nullable(),
    }),
  ),
})

const removalSchema = z.object({ id, result: z.literal("deleted") })

export type Question = z.infer<typeof questionSchema>
export type Questionnaire = z.infer<typeof questionnaireSchema>

// ---------------------------------------------------------------------------
// Formulários (a validação final é sempre da API)
// ---------------------------------------------------------------------------

const required = (max: number, message: string) =>
  z.string().trim().min(1, message).max(max, `Pode ter até ${max} caracteres.`)
const optional = (max: number) => z.string().trim().max(max, `Pode ter até ${max} caracteres.`)

export const questionnaireFormSchema = z
  .object({
    title_pt: required(150, msg("Escreve o título em português.")),
    description_pt: z.string().trim(),
    title_en: optional(150),
    description_en: z.string().trim(),
    max_attempts: z.string(),
  })
  // Sem título não há tradução: a descrição em inglês perdia-se sem aviso.
  .refine((values) => values.title_en !== "" || values.description_en === "", {
    path: ["title_en"],
    message: msg("Escreve o título em inglês ou apaga a descrição."),
  })

export const questionFormSchema = z.object({
  statement_pt: required(1000, msg("Escreve a pergunta em português.")),
  statement_en: optional(1000),
  options: z.array(
    z.object({
      /** Identifica a opção no formulário, também antes de ter id. */
      key: z.string(),
      id: z.number().optional(),
      text_pt: required(500, msg("Escreve a opção em português.")),
      text_en: optional(500),
    }),
  ),
  /** `key` da opção correta. Num rascunho, pode ficar por escolher. */
  correct: z.string().nullable(),
})

export type QuestionnaireFormValues = z.infer<typeof questionnaireFormSchema>
export type QuestionFormValues = z.infer<typeof questionFormSchema>

export function questionnaireToForm(questionnaire?: Questionnaire): QuestionnaireFormValues {
  const { pt, en } = questionnaire?.translations ?? {}
  return {
    title_pt: pt?.title ?? "",
    description_pt: pt?.description ?? "",
    title_en: en?.title ?? "",
    description_en: en?.description ?? "",
    max_attempts: String(questionnaire?.max_attempts ?? 2),
  }
}

export function questionToForm(question?: Question): QuestionFormValues {
  if (!question) {
    return {
      statement_pt: "",
      statement_en: "",
      options: ["nova-1", "nova-2"].map((key) => ({ key, text_pt: "", text_en: "" })),
      correct: null,
    }
  }
  const correct = question.options.find((option) => option.is_correct)
  return {
    statement_pt: question.translations.pt?.statement ?? "",
    statement_en: question.translations.en?.statement ?? "",
    options: question.options.map((option) => ({
      key: String(option.id),
      id: option.id,
      text_pt: option.translations.pt?.text ?? "",
      text_en: option.translations.en?.text ?? "",
    })),
    correct: correct ? String(correct.id) : null,
  }
}

/** Textos dos dois idiomas. Sem inglês: na criação não se envia, na alteração null remove-o. */
function texts<T>(pt: T, en: T | null, creating: boolean) {
  return creating && en === null ? { pt } : { pt, en }
}

function questionnaireBody(values: QuestionnaireFormValues, creating: boolean) {
  const text = (title: string, description: string) => ({
    title,
    description: description === "" ? null : description,
  })
  return {
    max_attempts: Number(values.max_attempts),
    translations: texts(
      text(values.title_pt, values.description_pt),
      values.title_en === "" ? null : text(values.title_en, values.description_en),
      creating,
    ),
  }
}

function questionBody(values: QuestionFormValues, creating: boolean) {
  return {
    translations: texts(
      { statement: values.statement_pt },
      values.statement_en === "" ? null : { statement: values.statement_en },
      creating,
    ),
    options: values.options.map((option) => ({
      id: option.id ?? null,
      is_correct: option.key === values.correct,
      translations: {
        pt: { text: option.text_pt },
        en: option.text_en === "" ? null : { text: option.text_en },
      },
    })),
  }
}

/**
 * Campo da API → campo do formulário da pergunta. Ex.: "options.1.translations.pt.text" →
 * "options.1.text_pt"; "questions.0.options" (regra de publicação) → "options".
 */
export function questionFieldFromApi(field: string | null | undefined) {
  const option = /^options\.(\d+)\.translations\.(pt|en)\b/.exec(field ?? "")
  if (option) return `options.${option[1]}.text_${option[2]}`
  if (/(^|\.)options\b/.test(field ?? "")) return "options"
  return formFieldFromApi(field)
}

// ---------------------------------------------------------------------------
// Pedidos
// ---------------------------------------------------------------------------

const ADMIN = "/admin"

export const listQuestionnaires = (resourceId: number, signal?: AbortSignal) =>
  apiFetch(`${ADMIN}/resources/${resourceId}/questionnaires`, z.array(questionnaireSchema), {
    signal,
  })

export const createQuestionnaire = (
  resourceId: number,
  type: QuestionnaireType["value"],
  values: QuestionnaireFormValues,
) =>
  apiFetch(`${ADMIN}/resources/${resourceId}/questionnaires`, questionnaireSchema, {
    method: "POST",
    body: { type, ...questionnaireBody(values, true) },
  })

export const updateQuestionnaire = (questionnaireId: number, values: QuestionnaireFormValues) =>
  apiFetch(`${ADMIN}/questionnaires/${questionnaireId}`, questionnaireSchema, {
    method: "PATCH",
    body: questionnaireBody(values, false),
  })

export const setQuestionnaireStatus = (questionnaireId: number, status: Questionnaire["status"]) =>
  apiFetch(`${ADMIN}/questionnaires/${questionnaireId}`, questionnaireSchema, {
    method: "PATCH",
    body: { status },
  })

export const removeQuestionnaire = (questionnaireId: number) =>
  apiFetch(`${ADMIN}/questionnaires/${questionnaireId}`, removalSchema, { method: "DELETE" })

export const createQuestion = (questionnaireId: number, values: QuestionFormValues) =>
  apiFetch(`${ADMIN}/questionnaires/${questionnaireId}/questions`, questionnaireSchema, {
    method: "POST",
    body: questionBody(values, true),
  })

export const updateQuestion = (questionId: number, values: QuestionFormValues) =>
  apiFetch(`${ADMIN}/questions/${questionId}`, questionnaireSchema, {
    method: "PATCH",
    body: questionBody(values, false),
  })

export const moveQuestion = (questionId: number, position: number) =>
  apiFetch(`${ADMIN}/questions/${questionId}`, questionnaireSchema, {
    method: "PATCH",
    body: { position },
  })

export const removeQuestion = (questionId: number) =>
  apiFetch(`${ADMIN}/questions/${questionId}`, questionnaireSchema, { method: "DELETE" })

// ---------------------------------------------------------------------------
// Apresentação
// ---------------------------------------------------------------------------

/** Tradução inglesa de uma pergunta e das suas opções: completa, incompleta ou nenhuma. */
export function englishCoverage(question: Question): "complete" | "partial" | "none" {
  const found = [
    question.translations.en !== undefined,
    ...question.options.map((option) => option.translations.en !== undefined),
  ]
  if (found.every(Boolean)) return "complete"
  return found.some(Boolean) ? "partial" : "none"
}

export const hasAttemptsError = (error: unknown) =>
  error instanceof ApiError && error.code === "questionnaire_has_attempts"
