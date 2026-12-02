import type { NextConfig } from "next"
import { PHASE_DEVELOPMENT_SERVER } from "next/constants"

// Endereço da API Flask usado pelo `next dev`. No Docker e em produção, o Nginx
// serve o export estático e encaminha /api para a API (ADR-0005).
const API_URL = process.env.API_URL ?? "http://localhost:5000"

const baseConfig: NextConfig = {
  // Export estático: o `next build` gera HTML, CSS e JS em out/, servidos pelo Nginx.
  output: "export",
  // O otimizador de imagens por omissão precisa de um servidor Node.js.
  images: { unoptimized: true },
  // Não gerar o AGENTS.md no `next dev`.
  agentRules: false,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
}

export default function config(phase: string): NextConfig {
  if (phase !== PHASE_DEVELOPMENT_SERVER) return baseConfig

  // Em desenvolvimento não há Nginx: o Next encaminha /api para o Flask, para o
  // browser ver uma só origem e o cookie da sessão funcionar (ADR-0003, ADR-0005).
  // Os rewrites não são permitidos com `output: "export"`, por isso sai aqui.
  // eslint-disable-next-line @typescript-eslint/no-unused-vars
  const { output, ...devConfig } = baseConfig
  return {
    ...devConfig,
    async rewrites() {
      return [{ source: "/api/:path*", destination: `${API_URL}/api/:path*` }]
    },
  }
}
