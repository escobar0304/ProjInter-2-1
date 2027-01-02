import { ACCOUNTS, logIn } from "./support/api"
import { expect, test } from "./support/fixtures"
import { fillLogin, openResource } from "./support/pages"

test.describe("Inscrição", () => {
  test("I01: a pesquisa filtra por texto e por tipo", async ({ page, resource }) => {
    const results = page.getByRole("region", { name: "Resultados da pesquisa" })
    const search = page.getByRole("search", { name: "Filtrar recursos" })
    await page.goto("/recursos")
    await search.getByRole("searchbox", { name: "Pesquisar" }).fill(resource.name.toLowerCase())
    await search.getByLabel("Tipo").selectOption("Workshop")
    await search.getByRole("button", { name: "Pesquisar" }).click()
    await expect(results.getByRole("listitem")).toHaveCount(1)
    await expect(results.getByRole("link", { name: resource.name })).toBeVisible()

    await search.getByLabel("Tipo").selectOption("Webinar")
    await search.getByRole("button", { name: "Pesquisar" }).click()
    await expect(results.getByText("Não foram encontrados recursos.")).toBeVisible()
    await expect(results.getByRole("listitem")).toHaveCount(0)
  })

  test("I02: sem sessão, o aluno entra e volta ao mesmo recurso", async ({ page, resource }) => {
    await openResource(page, resource)
    const main = page.getByRole("main")
    await expect(main.getByRole("button", { name: "Inscrever-me" })).toHaveCount(0)
    await main.getByRole("link", { name: "Entrar para me inscrever" }).click()
    await fillLogin(page, ACCOUNTS.ana)
    await expect(page).toHaveURL(`/recursos/ver?id=${resource.id}`)
    await expect(main.getByRole("button", { name: "Inscrever-me" })).toBeVisible()
  })

  test("I03: a inscrição fica registada e o conteúdo continua fechado", async ({
    page,
    resource,
  }) => {
    await logIn(page.request, ACCOUNTS.ana)
    await openResource(page, resource)
    const main = page.getByRole("main")
    await main.getByRole("button", { name: "Inscrever-me" }).click()
    await expect(main.getByText("Inscrição confirmada")).toBeVisible()
    await expect(main.getByRole("button", { name: "Inscrever-me" })).toHaveCount(0)
    await expect(main.getByText("Responde primeiro ao questionário de diagnóstico.")).toBeVisible()
    await expect(main.getByRole("button", { name: /^Abrir/ })).toHaveCount(0)

    await main.getByRole("link", { name: "Voltar aos recursos" }).click()
    const enrollment = page
      .getByRole("region", { name: "As minhas inscrições" })
      .getByRole("listitem")
      .filter({ hasText: resource.name })
    await expect(enrollment).toHaveCount(1)
    await expect(enrollment).toContainText("Por iniciar")
  })

  test("I04: a API recusa o conteúdo antes do diagnóstico", async ({ page, resource }) => {
    await logIn(page.request, ACCOUNTS.ana)
    await openResource(page, resource)
    await page.getByRole("button", { name: "Inscrever-me" }).click()
    await expect(page.getByText("Inscrição confirmada")).toBeVisible()
    // O pedido direto, sem passar pelos botões que a página esconde.
    const csrf = (await page.context().cookies()).find((cookie) => cookie.name === "csrf_token")
    const response = await page.request.post(`/api/v1/resources/${resource.id}/content?lang=pt`, {
      headers: { "X-CSRFToken": csrf?.value ?? "" },
    })
    expect(response.status()).toBe(403)
    expect(await response.json()).toMatchObject({ code: "diagnostic_required" })
  })

  test("I05: um recurso que não existe dá uma mensagem clara", async ({ page }) => {
    for (const id of ["999999999", "abc", ""]) {
      await page.goto(`/recursos/ver?id=${id}`)
      await expect(page.getByRole("main").getByRole("alert")).toHaveText("O recurso não existe.")
    }
  })
})
