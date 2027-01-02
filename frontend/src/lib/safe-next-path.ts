// Sem imports: os testes (tests/safe-next-path.test.mjs) correm este ficheiro diretamente no Node.

// Origem fictícia só para interpretar o valor como o browser o faria.
const BASE = "http://proximo.invalid"

/**
 * Endereço para onde voltar depois do login. Só aceita caminhos internos,
 * para o parâmetro não servir para redirecionar para outro site.
 *
 * O valor é interpretado como um URL, tal como o browser o faz: o browser ignora tabs e
 * mudanças de linha e trata «\» como «/», por isso «/\t/site.pt» seria «//site.pt», outro
 * site. Devolve o caminho normalizado, ou null se o valor sair do site.
 */
export function safeNextPath(value: string | null): string | null {
  if (!value || !value.startsWith("/")) return null
  let url: URL
  try {
    url = new URL(value, BASE)
  } catch {
    return null
  }
  if (url.origin !== BASE) return null
  const path = url.pathname + url.search + url.hash
  // «/.//site.pt» normaliza para «//site.pt», que o router abriria como outro site.
  if (path.startsWith("//")) return null
  return path
}
