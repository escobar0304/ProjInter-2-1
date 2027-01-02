import type { APIRequestContext } from "@playwright/test"

import { callApi } from "./api"

export const QUESTION_COUNT = 3
export const MAX_ATTEMPTS = 2

export type QuestionnaireKind = "diagnostic" | "final"

export type TrainingResource = {
  id: number
  name: string
  levels: string[]
  questionnaires: Record<QuestionnaireKind, { id: number; title: string }>
}

const pt = <T>(text: T) => ({ translations: { pt: text } })

/** O enunciado e as opções da pergunta n. A certa é sempre a primeira. */
export const questionText = (kind: QuestionnaireKind, n: number) =>
  `${kind === "diagnostic" ? "Diagnóstico" : "Final"}, pergunta n.º ${n}: qual é a opção certa?`
export const rightOption = (n: number) => `Opção certa ${n}`
export const wrongOption = (n: number) => `Opção errada ${n}`

/**
 * Cria e publica, pela API do backoffice (US_C001, US_C002), um recurso com dois níveis e os dois
 * questionários. Cada teste tem o seu: assim sabe as respostas certas, começa sem inscrições e
 * pode repetir-se na mesma base de dados.
 */
export async function createResource(
  manager: APIRequestContext,
  name: string,
): Promise<TrainingResource> {
  const [area] = await callApi<{ id: number }[]>(manager, "GET", "/health-areas?lang=pt")
  const { id } = await callApi<{ id: number }>(manager, "POST", "/admin/resources", {
    health_area_id: area.id,
    type: "workshop",
    ...pt({ name, description: "Recurso criado pelos testes funcionais (US_C013)." }),
  })

  const levels = ["Conceitos", "Na prática"]
  for (const title of levels) {
    await callApi(manager, "POST", `/admin/resources/${id}/levels`, {
      status: "published",
      ...pt({ title, description: `Texto do nível «${title}».` }),
    })
  }

  const questionnaires = {
    diagnostic: await createQuestionnaire(manager, id, "diagnostic"),
    final: await createQuestionnaire(manager, id, "final"),
  }
  await callApi(manager, "PATCH", `/admin/resources/${id}`, { status: "published" })
  return { id, name, levels, questionnaires }
}

async function createQuestionnaire(
  manager: APIRequestContext,
  resourceId: number,
  kind: QuestionnaireKind,
) {
  const title = kind === "diagnostic" ? "O que já sabes" : "O que aprendeste"
  const { id } = await callApi<{ id: number }>(
    manager,
    "POST",
    `/admin/resources/${resourceId}/questionnaires`,
    { type: kind, max_attempts: MAX_ATTEMPTS, ...pt({ title }) },
  )
  for (let n = 1; n <= QUESTION_COUNT; n++) {
    await callApi(manager, "POST", `/admin/questionnaires/${id}/questions`, {
      ...pt({ statement: questionText(kind, n) }),
      options: [
        { is_correct: true, ...pt({ text: rightOption(n) }) },
        { is_correct: false, ...pt({ text: wrongOption(n) }) },
      ],
    })
  }
  await callApi(manager, "PATCH", `/admin/questionnaires/${id}`, { status: "published" })
  return { id, title }
}

/** Com inscrições, a API arquiva o recurso em vez de o apagar: deixa de aparecer na pesquisa. */
export async function removeResource(manager: APIRequestContext, id: number) {
  await callApi(manager, "DELETE", `/admin/resources/${id}`)
}

// --- Passos do aluno pela API, para chegar depressa ao ponto que o teste quer verificar ---

export async function enroll(student: APIRequestContext, resource: TrainingResource) {
  await callApi(student, "POST", `/resources/${resource.id}/enrollments`)
}

/** Submete uma tentativa com as primeiras `correct` respostas certas e as outras erradas. */
export async function submitAttempt(
  student: APIRequestContext,
  resource: TrainingResource,
  kind: QuestionnaireKind,
  correct: number,
) {
  const path = `/questionnaires/${resource.questionnaires[kind].id}`
  const { questions } = await callApi<{
    questions: { id: number; options: { id: number }[] }[]
  }>(student, "GET", path)
  const { attempts } = await callApi<{ attempts: unknown[] }>(student, "GET", `${path}/attempts`)
  await callApi(student, "POST", `${path}/attempts`, {
    attempt_number: attempts.length + 1,
    answers: questions.map((question, index) => ({
      question_id: question.id,
      answer_option_id: question.options[index < correct ? 0 : 1].id,
    })),
  })
}

/** Abre e conclui todos os níveis, o que desbloqueia o questionário final. */
export async function completeLevels(student: APIRequestContext, resource: TrainingResource) {
  const { levels } = await callApi<{ levels: { id: number }[] }>(
    student,
    "GET",
    `/resources/${resource.id}?lang=pt`,
  )
  for (const level of levels) {
    await callApi(student, "POST", `/resources/${resource.id}/levels/${level.id}/content?lang=pt`, {
      completed: true,
    })
  }
}
