// Regresso depois do login (?proximo=): só caminhos do próprio site.
// Corre com `npm test` (Node 22, que lê o TypeScript sem compilar).
import assert from "node:assert/strict"
import { test } from "node:test"

import { safeNextPath } from "../src/lib/safe-next-path.ts"

test("aceita caminhos internos, com parâmetros e âncora", () => {
  assert.equal(safeNextPath("/perfil"), "/perfil")
  assert.equal(safeNextPath("/questionarios/responder?id=9"), "/questionarios/responder?id=9")
  assert.equal(safeNextPath("/recursos/ver?id=5#materiais"), "/recursos/ver?id=5#materiais")
  assert.equal(safeNextPath("/"), "/")
})

test("recusa valores vazios e endereços que não começam por /", () => {
  for (const value of [null, "", "perfil", "https://site.pt", "javascript:alert(1)", " /perfil"]) {
    assert.equal(safeNextPath(value), null, JSON.stringify(value))
  }
})

test("recusa endereços que o browser abriria noutro site", () => {
  const outside = [
    "//site.pt",
    "/\\site.pt",
    "/\t/site.pt",
    "/\n/site.pt",
    "/\r/site.pt",
    "/\\\\site.pt",
    "/\t\\site.pt",
    "/.//site.pt",
    "/..//site.pt",
    "/%2e//site.pt",
  ]
  for (const value of outside) {
    assert.equal(safeNextPath(value), null, JSON.stringify(value))
  }
})

test("o caminho devolvido fica dentro do site quando o browser o abre", () => {
  const values = [
    "/perfil",
    "/a/../b",
    "/./x",
    "/x//y",
    "/%2F%2Fsite.pt",
    "/@site.pt",
    "/;/site.pt",
  ]
  for (const value of values) {
    const next = safeNextPath(value)
    if (next === null) continue
    assert.equal(new URL(next, "https://plataforma.pt").origin, "https://plataforma.pt", value)
  }
})
