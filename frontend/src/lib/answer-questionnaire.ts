import { z } from "zod"

import { apiFetch } from "@/lib/api"

/**
 * Responder a um questionário (US_C004; UC25 e UC27, RF18 a RF20).
 *
 * As perguntas vêm de GET /questionnaires/<id>, sem dizer qual é a opção correta. A correção,
 * a ordem do recurso e o máximo de tentativas são da API (US_C005): a página só mostra o que
 * ela responde.
 */
const id = z.number().int().positive()

const optionSchema = z.object({
  id,
  position: z.number().int(),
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

const titleSchema = z.object({ title: z.string(), description: z.string().nullable() })

const questionnaireSchema = z.object({
  id,
  type: z.enum(["diagnostic", "final"]),
  max_attempts: z.number().int(),
  resource: z.object({
    id,
    translations: z.object({
      pt: z.object({ name: z.string() }).optional(),
      en: z.object({ name: z.string() }).optional(),
    }),
  }),
  diagnostic_id: id.nullable(),
  translations: z.object({ pt: titleSchema.optional(), en: titleSchema.optional() }),
  questions: z.array(questionSchema).min(1),
})

const attemptSchema = z.object({
  attempt_number: z.number().int(),
  // O Decimal da API chega como texto ("66.67").
  score: z.coerce.number(),
  submitted_at: z.iso.datetime({ offset: true }),
})

const myAttemptsSchema = z.object({
  max_attempts: z.number().int(),
  attempts: z.array(attemptSchema),
  attempts_left: z.number().int(),
  blocked_reason: z
    .enum(["not_enrolled", "diagnostic_required", "content_required", "no_attempts_left"])
    .nullable(),
})

const resultSchema = attemptSchema.extend({
  correct: z.number().int(),
  total: z.number().int(),
  attempts_left: z.number().int(),
  resource_completed: z.boolean(),
})

export type QuestionToAnswer = z.infer<typeof questionSchema>
export type QuestionnaireToAnswer = z.infer<typeof questionnaireSchema>
export type AttemptSummary = z.infer<typeof attemptSchema>
export type MyAttempts = z.infer<typeof myAttemptsSchema>
export type AttemptResult = z.infer<typeof resultSchema>

/** Opção escolhida em cada pergunta: { id da pergunta: id da opção }. */
export type Answers = Record<number, number>

export type Submission = {
  attempt_number: number
  answers: { question_id: number; answer_option_id: number }[]
}

export const getQuestionnaire = (questionnaireId: number, signal?: AbortSignal) =>
  apiFetch(`/questionnaires/${questionnaireId}`, questionnaireSchema, { signal })

export const getMyAttempts = (questionnaireId: number, signal?: AbortSignal) =>
  apiFetch(`/questionnaires/${questionnaireId}/attempts`, myAttemptsSchema, { signal })

export const submitAttempt = (questionnaireId: number, submission: Submission) =>
  apiFetch(`/questionnaires/${questionnaireId}/attempts`, resultSchema, {
    method: "POST",
    body: submission,
  })

/**
 * A opção escolhida numa pergunta ou, se não houver, undefined. Uma opção que já não existe
 * (o Manager mudou a pergunta entretanto) conta como não escolhida.
 */
export const chosenOption = (question: QuestionToAnswer, answers: Answers) =>
  question.options.find((option) => option.id === answers[question.id])

/**
 * Resultado de uma tentativa já gravada. A lista das tentativas só traz a classificação, e o
 * número de certas calcula-se a partir dela: score = 100 × certas / total, com duas casas.
 */
export function resultFromAttempt(
  attempt: AttemptSummary,
  mine: MyAttempts,
  questionnaire: QuestionnaireToAnswer,
): AttemptResult {
  const total = questionnaire.questions.length
  return {
    ...attempt,
    correct: Math.round((attempt.score * total) / 100),
    total,
    attempts_left: mine.attempts_left,
    // A primeira tentativa do final conclui o recurso, seja qual for a classificação.
    resource_completed: questionnaire.type === "final",
  }
}
