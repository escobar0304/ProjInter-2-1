import { test as base, type APIRequestContext } from "@playwright/test"

import { ACCOUNTS, logIn } from "./api"
import { createResource, removeResource, type TrainingResource } from "./resource"

/**
 * O `test` destes testes, com um recurso novo em cada um (`resource`). Não precisa de acesso à
 * base de dados: tudo passa pela API, como na aplicação.
 */
export const test = base.extend<
  { resource: TrainingResource },
  { managerRequest: APIRequestContext }
>({
  managerRequest: [
    async ({ playwright }, provide, workerInfo) => {
      const request = await playwright.request.newContext({
        baseURL: workerInfo.project.use.baseURL,
      })
      await logIn(request, ACCOUNTS.manager)
      await provide(request)
      await request.dispose()
    },
    { scope: "worker" },
  ],
  resource: async ({ managerRequest }, provide, testInfo) => {
    // Nome único: o histórico do aluno guarda os recursos das execuções anteriores.
    const name = `Teste funcional ${testInfo.testId.slice(-6)}-${Date.now()}`
    const resource = await createResource(managerRequest, name)
    await provide(resource)
    await removeResource(managerRequest, resource.id)
  },
})

export { expect } from "@playwright/test"
