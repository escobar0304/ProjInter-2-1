import { ACCOUNTS } from "./support/api"
import { expect, test } from "./support/fixtures"
import {
  answerAll,
  expectHistory,
  fillLogin,
  historyCard,
  openResource,
  submitAnswers,
} from "./support/pages"

// Percurso principal (docs/testes/plano-testes-funcionais.md), todo pela interface e sem
// recarregar a página a meio, como faz o aluno.
test("P01: da entrada ao histórico, com o diagnóstico, o conteúdo e o final", async ({
  page,
  resource,
}) => {
  const main = page.getByRole("main")

  await test.step("entrar", async () => {
    await page.goto("/entrar")
    await fillLogin(page, ACCOUNTS.ana)
    await expect(page).toHaveURL("/")
    await expect(page.getByRole("link", { name: /^Ana\b.*o meu perfil$/ })).toBeVisible()
  })

  await test.step("pesquisar e abrir o recurso", async () => {
    await page.getByRole("link", { name: "Formação" }).first().click()
    await page.getByRole("searchbox", { name: "Pesquisar" }).fill(resource.name)
    await page.getByRole("button", { name: "Pesquisar" }).click()
    await page
      .getByRole("region", { name: "Resultados da pesquisa" })
      .getByRole("link", { name: resource.name })
      .click()
    await expect(page.getByRole("heading", { level: 1, name: resource.name })).toBeVisible()
  })

  await test.step("inscrever", async () => {
    await main.getByRole("button", { name: "Inscrever-me" }).click()
    await expect(main.getByText("Inscrição confirmada")).toBeVisible()
    await expect(main.getByText("Responde primeiro ao questionário de diagnóstico.")).toBeVisible()
  })

  await test.step("responder ao diagnóstico: 1 certa em 3", async () => {
    await main.getByRole("link", { name: "Questionário de diagnóstico" }).click()
    await answerAll(page, "diagnostic", 1)
    await submitAnswers(page, 1)
    await expect(page.getByRole("heading", { level: 1, name: "Tiveste 33,33%" })).toBeFocused()
    await expect(main.getByText("Acertaste 1 de 3 perguntas.")).toBeVisible()
  })

  await test.step("ver o conteúdo", async () => {
    await main.getByRole("link", { name: "Ver o conteúdo" }).click()
    await expect(main.getByText("O questionário final fica disponível depois")).toBeVisible()
    for (const [index, title] of resource.levels.entries()) {
      await main.getByRole("button", { name: `Abrir nível ${index + 1}` }).click()
      const level = main.getByRole("listitem").filter({ hasText: title })
      await expect(level.getByText(`Texto do nível «${title}».`)).toBeVisible()
      await level.getByRole("button", { name: "Marcar como concluído" }).click()
      await expect(level.getByText("Concluído", { exact: true })).toBeVisible()
    }
  })

  await test.step("responder ao final: tudo certo", async () => {
    await main.getByRole("link", { name: "Questionário final" }).click()
    await answerAll(page, "final", 3)
    await submitAnswers(page, 1)
    await expect(page.getByRole("heading", { level: 1, name: "Tiveste 100%" })).toBeFocused()
    await expect(main.getByText("Concluíste este recurso.")).toBeVisible()
  })

  await test.step("ver o histórico", async () => {
    await page.getByRole("link", { name: "Os meus recursos" }).click()
    await expect(page).toHaveURL("/os-meus-recursos")
    await expectHistory(page, resource, {
      status: "Concluído",
      diagnostic: "33,33%",
      final: "100%",
    })
    await expect(historyCard(page, resource).getByText(/Conclusão em \d+ de /)).toBeVisible()
  })

  await test.step("a ligação à evolução aponta para este recurso", async () => {
    // A página é da US_C007: o que ela mostra está no E01 (progress.spec.ts).
    await expect(
      historyCard(page, resource).getByRole("link", { name: /^Ver a minha evolução/ }),
    ).toHaveAttribute("href", `/evolucao?recurso=${resource.id}`)
  })
})

test("P02: depois de recarregar a página, o progresso continua gravado", async ({
  page,
  resource,
}) => {
  const main = page.getByRole("main")
  await page.goto("/entrar")
  await fillLogin(page, ACCOUNTS.ana)
  await expect(page).toHaveURL("/")
  await openResource(page, resource)
  await main.getByRole("button", { name: "Inscrever-me" }).click()
  await expect(main.getByText("Inscrição confirmada")).toBeVisible()
  await page.reload()
  await expect(main.getByText("Inscrição confirmada")).toBeVisible()

  await main.getByRole("link", { name: "Questionário de diagnóstico" }).click()
  await answerAll(page, "diagnostic", 2)
  await submitAnswers(page, 1)
  await expect(page.getByRole("heading", { level: 1, name: "Tiveste 66,67%" })).toBeVisible()

  await openResource(page, resource)
  await main.getByRole("button", { name: "Abrir nível 1" }).click()
  await main.getByRole("button", { name: "Marcar como concluído" }).click()
  await expect(main.getByText("Concluído", { exact: true })).toBeVisible()
  await page.reload()
  await expect(main.getByText("Concluído", { exact: true })).toHaveCount(1)
  await expect(main.getByText("O questionário final fica disponível depois")).toBeVisible()
})
