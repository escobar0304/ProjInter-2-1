import { readFile } from "node:fs/promises"

import { ACCOUNTS, logIn } from "./support/api"
import { expect, test } from "./support/fixtures"
import { expectHistory, fillLogin, historyCard } from "./support/pages"
import {
  completeLevels,
  enroll,
  QUESTION_COUNT,
  questionText,
  removeResource,
  rightOption,
  submitAttempt,
  wrongOption,
} from "./support/resource"

test.describe("Histórico", () => {
  test("H01: sem sessão, pede a entrada e volta ao histórico", async ({ page }) => {
    await page.goto("/os-meus-recursos")
    await expect(page).toHaveURL("/entrar?proximo=%2Fos-meus-recursos")
    await fillLogin(page, ACCOUNTS.ana)
    await expect(page).toHaveURL("/os-meus-recursos")
    await expect(page.getByRole("heading", { level: 1, name: "Os meus recursos" })).toBeVisible()
  })

  test("H02: o estado e as classificações em cada passo", async ({ page, resource }) => {
    await logIn(page.request, ACCOUNTS.ana)
    await enroll(page.request, resource)
    await page.goto("/os-meus-recursos")
    await expectHistory(page, resource, {
      status: "Por iniciar",
      diagnostic: "Sem classificação",
      final: "Sem classificação",
    })

    await submitAttempt(page.request, resource, "diagnostic", 0)
    await page.reload()
    // 0% é uma classificação, diferente de não ter respondido.
    await expectHistory(page, resource, {
      status: "Em curso",
      diagnostic: "0%",
      final: "Sem classificação",
    })

    await completeLevels(page.request, resource)
    await submitAttempt(page.request, resource, "final", 2)
    await page.reload()
    await expectHistory(page, resource, {
      status: "Concluído",
      diagnostic: "0%",
      final: "66,67%",
    })
  })

  test("H03: a segunda tentativa não muda a classificação do histórico", async ({
    page,
    resource,
  }) => {
    await logIn(page.request, ACCOUNTS.ana)
    await enroll(page.request, resource)
    await submitAttempt(page.request, resource, "diagnostic", 1)
    await submitAttempt(page.request, resource, "diagnostic", 3)
    await page.goto("/os-meus-recursos")
    await expectHistory(page, resource, {
      status: "Em curso",
      diagnostic: "33,33%",
      final: "Sem classificação",
    })
  })

  test("H04: o filtro por estado", async ({ page, resource }) => {
    await logIn(page.request, ACCOUNTS.ana)
    await enroll(page.request, resource)
    await page.goto("/os-meus-recursos")
    const filters = page.getByRole("group", { name: "Filtrar por estado" })
    const card = historyCard(page, resource)
    await expect(card).toBeVisible()

    const notStarted = filters.getByRole("button", { name: /^Por iniciar \(\d+\)$/ })
    await notStarted.click()
    await expect(notStarted).toHaveAttribute("aria-pressed", "true")
    await expect(card).toBeVisible()
    await filters.getByRole("button", { name: /^Concluído \(\d+\)$/ }).click()
    await expect(card).toHaveCount(0)
    await filters.getByRole("button", { name: /^Todos \(\d+\)$/ }).click()
    await expect(card).toBeVisible()
  })

  test("H05: um recurso arquivado continua no histórico, sem ligação", async ({
    page,
    resource,
    managerRequest,
  }) => {
    await logIn(page.request, ACCOUNTS.ana)
    await enroll(page.request, resource)
    await submitAttempt(page.request, resource, "diagnostic", 3)
    await removeResource(managerRequest, resource.id)
    await page.goto("/os-meus-recursos")
    await expectHistory(page, resource, {
      status: "Em curso",
      diagnostic: "100%",
      final: "Sem classificação",
    })
    const card = historyCard(page, resource)
    await expect(card.getByText("Recurso indisponível")).toBeVisible()
    await expect(card.getByRole("link", { name: /^Ver o recurso/ })).toHaveCount(0)
  })

  test("H06: exportar os resultados em CSV", async ({ page, resource }) => {
    await logIn(page.request, ACCOUNTS.ana)
    await enroll(page.request, resource)
    await submitAttempt(page.request, resource, "diagnostic", 1)
    await page.goto("/os-meus-recursos")
    const downloading = page.waitForEvent("download")
    await page.getByRole("link", { name: "Exportar CSV" }).click()
    const download = await downloading
    expect(download.suggestedFilename()).toBe("os-meus-resultados.csv")

    const content = await readFile(await download.path(), "utf-8")
    // O BOM, para o Excel abrir os acentos certos.
    expect(content.startsWith("\uFEFFRecurso;Questionário;Tentativa;")).toBe(true)
    const rows = content
      .split("\r\n")
      .filter((line) => line.startsWith(`${resource.name};`))
      .map((line) => line.split(";"))
    expect(rows).toHaveLength(QUESTION_COUNT)
    for (const [index, row] of rows.entries()) {
      const n = index + 1
      const [, title, attempt, score, , question, answer, correct] = row
      expect([title, attempt, score]).toEqual([
        resource.questionnaires.diagnostic.title,
        "1",
        "33,33",
      ])
      expect([question, answer]).toEqual([
        questionText("diagnostic", n),
        n === 1 ? rightOption(n) : wrongOption(n),
      ])
      // Ainda há uma tentativa: a coluna «Correta» fica vazia.
      expect(correct).toBe("")
    }
  })

  // Os dois testes da Inês ficam no mesmo ficheiro, para não correrem ao mesmo tempo: um deles
  // muda o idioma do perfil.
  test("H07: cada aluno só vê o seu histórico", async ({ page, resource, browser }) => {
    const ana = await browser.newContext()
    await logIn(ana.request, ACCOUNTS.ana)
    await enroll(ana.request, resource)
    await ana.close()

    await logIn(page.request, ACCOUNTS.ines)
    await page.goto("/os-meus-recursos")
    const main = page.getByRole("main")
    await expect(main.getByText("Ainda não tens inscrições.")).toBeVisible()
    await expect(historyCard(page, resource)).toHaveCount(0)
    await main.getByRole("link", { name: "Ver os recursos formativos" }).click()
    await expect(page).toHaveURL("/recursos")
  })

  test("H08: a página em inglês", async ({ page }) => {
    await logIn(page.request, ACCOUNTS.ines)
    await page.goto("/os-meus-recursos")
    await expect(page.getByText("Ainda não tens inscrições.")).toBeVisible()
    const saved = () =>
      page.waitForResponse((response) => response.request().method() === "PATCH" && response.ok())
    const english = saved()
    await page.getByRole("button", { name: "English" }).first().click()
    await english
    try {
      await expect(page.getByRole("heading", { level: 1, name: "My resources" })).toBeVisible()
      await expect(page.locator("html")).toHaveAttribute("lang", "en-GB")
      await expect(page.getByText("Ainda não tens inscrições.")).toHaveCount(0)
    } finally {
      // O idioma fica no perfil: volta a ficar como estava.
      const portuguese = saved()
      await page.getByRole("button", { name: "Português" }).first().click()
      await portuguese
    }
    await expect(page.getByRole("heading", { level: 1, name: "Os meus recursos" })).toBeVisible()
  })
})
