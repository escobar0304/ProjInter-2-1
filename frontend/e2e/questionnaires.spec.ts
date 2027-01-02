import { ACCOUNTS, logIn } from "./support/api"
import { expect, test } from "./support/fixtures"
import { answerAll, openQuestionnaire, submitAnswers } from "./support/pages"
import {
  completeLevels,
  enroll,
  QUESTION_COUNT,
  questionText,
  submitAttempt,
} from "./support/resource"

test.describe("Questionários", () => {
  test.beforeEach(async ({ page }) => {
    await logIn(page.request, ACCOUNTS.ana)
  })

  test("Q01: sem inscrição, a página liga ao recurso", async ({ page, resource }) => {
    await openQuestionnaire(page, resource, "diagnostic")
    const main = page.getByRole("main")
    await expect(main.getByRole("heading", { name: "Falta a inscrição" })).toBeVisible()
    await main.getByRole("link", { name: "Ir para o recurso" }).click()
    await expect(page).toHaveURL(`/recursos/ver?id=${resource.id}`)
  })

  test("Q02: o final pede primeiro o diagnóstico e depois o conteúdo", async ({
    page,
    resource,
  }) => {
    const main = page.getByRole("main")
    await enroll(page.request, resource)
    await openQuestionnaire(page, resource, "final")
    await expect(main.getByRole("heading", { name: "Falta o diagnóstico" })).toBeVisible()
    await expect(main.getByRole("radio")).toHaveCount(0)
    await main.getByRole("link", { name: "Responder ao diagnóstico" }).click()
    await expect(
      page.getByRole("heading", { level: 1, name: resource.questionnaires.diagnostic.title }),
    ).toBeVisible()

    await submitAttempt(page.request, resource, "diagnostic", 1)
    await openQuestionnaire(page, resource, "final")
    await expect(main.getByRole("heading", { name: "Falta ver o conteúdo" })).toBeVisible()
    await expect(main.getByRole("radio")).toHaveCount(0)
  })

  test("Q03: não se submete com perguntas por responder", async ({ page, resource }) => {
    const main = page.getByRole("main")
    await enroll(page.request, resource)
    await openQuestionnaire(page, resource, "diagnostic")
    await main.getByRole("radio").first().check()
    await main.getByRole("button", { name: "Seguinte" }).click()
    await expect(main.getByText(`Pergunta 2 de ${QUESTION_COUNT}`)).toBeVisible()
    await main.getByRole("button", { name: "Seguinte" }).click()
    await expect(main.getByText(`Pergunta 3 de ${QUESTION_COUNT}`)).toBeVisible()
    await main.getByRole("radio").first().check()
    await main.getByRole("button", { name: "Rever respostas" }).click()

    await expect(main.getByText("Falta responder a 1 pergunta.")).toBeVisible()
    await expect(main.getByRole("button", { name: "Submeter respostas" })).toHaveCount(0)
    await main.getByRole("button", { name: "Responder ao que falta" }).click()
    await expect(main.getByRole("group", { name: questionText("diagnostic", 2) })).toBeVisible()
    await main.getByRole("radio").first().check()
    await main.getByRole("button", { name: "Rever respostas" }).click()
    await submitAnswers(page, 1)
    await expect(page.getByRole("heading", { level: 1, name: "Tiveste 100%" })).toBeVisible()
  })

  test("Q04: responder e submeter só com o teclado", async ({ page, resource }) => {
    await enroll(page.request, resource)
    await openQuestionnaire(page, resource, "diagnostic")
    await page.getByRole("radio").first().focus()
    for (let n = 1; n <= QUESTION_COUNT; n++) {
      const question = page.getByRole("group", { name: questionText("diagnostic", n) })
      await expect(question).toBeVisible()
      // Depois da primeira, o foco está no enunciado: Tab entra nas opções.
      if (n > 1) await page.keyboard.press("Tab")
      await page.keyboard.press("Space")
      await expect(question.getByRole("radio").first()).toBeChecked()
      await page.keyboard.press("ArrowDown")
      await expect(question.getByRole("radio").nth(1)).toBeChecked()
      await page.keyboard.press("Enter")
    }
    await expect(page.getByRole("heading", { name: "Revê as tuas respostas" })).toBeFocused()
    const submit = page.getByRole("button", { name: "Submeter respostas" })
    for (let i = 0; i <= QUESTION_COUNT; i++) await page.keyboard.press("Tab")
    await expect(submit).toBeFocused()
    await page.keyboard.press("Enter")
    // A janela abre com o foco em «Cancelar».
    await expect(page.getByRole("button", { name: "Cancelar" })).toBeFocused()
    await page.keyboard.press("Tab")
    await page.keyboard.press("Enter")
    await expect(page.getByRole("heading", { level: 1, name: "Tiveste 0%" })).toBeFocused()
  })

  test("Q05: a segunda tentativa e o fim das tentativas", async ({ page, resource }) => {
    const main = page.getByRole("main")
    await enroll(page.request, resource)
    await openQuestionnaire(page, resource, "diagnostic")
    await answerAll(page, "diagnostic", 1)
    await submitAnswers(page, 1)
    await expect(main.getByText("Ainda tens 1 tentativa.")).toBeVisible()

    await main.getByRole("button", { name: "Responder outra vez" }).click()
    await expect(main.getByText("Tentativa 2 de 2")).toBeVisible()
    await expect(main.getByRole("radio", { checked: true })).toHaveCount(0)
    await answerAll(page, "diagnostic", 2)
    await submitAnswers(page, 2)
    await expect(page.getByRole("heading", { level: 1, name: "Tiveste 66,67%" })).toBeVisible()
    await expect(main.getByText("Já não tens mais tentativas.")).toBeVisible()
    await expect(main.getByRole("button", { name: "Responder outra vez" })).toHaveCount(0)

    await page.reload()
    await expect(main.getByText("Já usaste todas as tentativas deste questionário.")).toBeVisible()
    await expect(main.getByText("Tentativa 1 de 2")).toBeVisible()
    await expect(main.getByText("Tentativa 2 de 2")).toBeVisible()
  })

  test("Q06: a mesma tentativa em dois separadores fica gravada uma só vez", async ({
    page,
    context,
    resource,
  }) => {
    await enroll(page.request, resource)
    const other = await context.newPage()
    await openQuestionnaire(page, resource, "diagnostic")
    await openQuestionnaire(other, resource, "diagnostic")
    await answerAll(page, "diagnostic", 1)
    await answerAll(other, "diagnostic", 3)
    await submitAnswers(page, 1)
    await expect(page.getByRole("heading", { level: 1, name: "Tiveste 33,33%" })).toBeVisible()
    await submitAnswers(other, 1)
    await expect(other.getByText("Esta tentativa já tinha sido submetida.")).toBeVisible()
    await expect(other.getByRole("heading", { level: 1, name: "Tiveste 33,33%" })).toBeVisible()
    await expect(other.getByText("Ainda tens 1 tentativa.")).toBeVisible()
  })

  test("Q07: se a ligação falhar, as respostas continuam na página", async ({
    page,
    context,
    resource,
  }) => {
    await enroll(page.request, resource)
    await openQuestionnaire(page, resource, "diagnostic")
    await answerAll(page, "diagnostic", 2)
    await context.route("**/attempts", (route) => route.abort("internetdisconnected"))
    await submitAnswers(page, 1)
    await expect(
      page.getByRole("alert").filter({ hasText: "Não foi possível submeter as respostas" }),
    ).toBeVisible()
    await context.unroute("**/attempts")
    await submitAnswers(page, 1)
    await expect(page.getByRole("heading", { level: 1, name: "Tiveste 66,67%" })).toBeVisible()
  })

  test("Q08: o browser nunca recebe a opção certa", async ({ page, resource }) => {
    await enroll(page.request, resource)
    await submitAttempt(page.request, resource, "diagnostic", 1)
    await completeLevels(page.request, resource)
    const bodies: Promise<unknown>[] = []
    page.on("response", (response) => {
      if (response.url().includes("/api/v1/questionnaires/")) bodies.push(response.json())
    })
    await openQuestionnaire(page, resource, "final")
    await answerAll(page, "final", 1)
    await submitAnswers(page, 1)
    await expect(page.getByRole("heading", { level: 1, name: "Tiveste 33,33%" })).toBeVisible()
    // As perguntas e o resultado passaram mesmo por aqui.
    const received = await Promise.all(bodies)
    expect(received).toContainEqual(expect.objectContaining({ questions: expect.any(Array) }))
    expect(received).toContainEqual(expect.objectContaining({ score: "33.33" }))
    expect(JSON.stringify(received)).not.toContain("is_correct")
  })
})
