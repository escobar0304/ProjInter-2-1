import type { Page } from "@playwright/test"

import { expect } from "./fixtures"
import { PASSWORD } from "./api"
import {
  MAX_ATTEMPTS,
  QUESTION_COUNT,
  questionText,
  rightOption,
  wrongOption,
  type QuestionnaireKind,
  type TrainingResource,
} from "./resource"

/** Preenche e envia o formulário de /entrar, que tem de estar aberto. */
export async function fillLogin(page: Page, email: string) {
  await page.getByLabel("Email").fill(email)
  await page.getByLabel("Palavra-passe", { exact: true }).fill(PASSWORD)
  await page.locator("main").getByRole("button", { name: "Entrar", exact: true }).click()
}

export async function openResource(page: Page, resource: TrainingResource) {
  await page.goto(`/recursos/ver?id=${resource.id}`)
  await expect(page.getByRole("heading", { level: 1, name: resource.name })).toBeVisible()
}

export async function openQuestionnaire(
  page: Page,
  resource: TrainingResource,
  kind: QuestionnaireKind,
) {
  await page.goto(`/questionarios/responder?id=${resource.questionnaires[kind].id}`)
  await expect(
    page.getByRole("heading", { level: 1, name: resource.questionnaires[kind].title }),
  ).toBeVisible()
}

/** Responde a todas as perguntas: as primeiras `correct` certas, as outras erradas. */
export async function answerAll(page: Page, kind: QuestionnaireKind, correct: number) {
  for (let n = 1; n <= QUESTION_COUNT; n++) {
    await expect(page.getByText(`Pergunta ${n} de ${QUESTION_COUNT}`)).toBeVisible()
    const question = page.getByRole("group", { name: questionText(kind, n) })
    await question.getByLabel(n <= correct ? rightOption(n) : wrongOption(n)).check()
    await page
      .getByRole("button", { name: n === QUESTION_COUNT ? "Rever respostas" : "Seguinte" })
      .click()
  }
  await expect(page.getByRole("heading", { name: "Revê as tuas respostas" })).toBeVisible()
}

/** Na revisão: «Submeter respostas» e a confirmação. */
export async function submitAnswers(page: Page, attempt: number) {
  await page.getByRole("button", { name: "Submeter respostas" }).click()
  const dialog = page.getByRole("alertdialog", { name: "Submeter as respostas?" })
  await expect(dialog).toContainText(`A tentativa ${attempt} de ${MAX_ATTEMPTS} fica gravada`)
  await dialog.getByRole("button", { name: "Submeter" }).click()
}

/** O cartão de um recurso em «Os meus recursos». */
export function historyCard(page: Page, resource: TrainingResource) {
  return page
    .getByRole("main")
    .getByRole("listitem")
    .filter({ has: page.getByRole("heading", { level: 2, name: resource.name }) })
}

/** O estado e as duas classificações de um cartão do histórico. */
export async function expectHistory(
  page: Page,
  resource: TrainingResource,
  { status, diagnostic, final }: { status: string; diagnostic: string; final: string },
) {
  const card = historyCard(page, resource)
  await expect(card.getByText(status, { exact: true })).toBeVisible()
  await expect(card.getByRole("definition")).toHaveText([diagnostic, final])
}
