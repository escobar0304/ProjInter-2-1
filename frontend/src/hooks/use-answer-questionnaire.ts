"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { SESSION_QUERY_KEY } from "@/hooks/use-session"
import {
  getMyAttempts,
  getQuestionnaire,
  resultFromAttempt,
  submitAttempt,
  type AttemptResult,
  type MyAttempts,
  type QuestionnaireToAnswer,
  type Submission,
} from "@/lib/answer-questionnaire"
import { ApiError } from "@/lib/api"

const questionnaireKey = (id: number) => ["questionnaire", id] as const
const attemptsKey = (id: number) => ["questionnaire", id, "attempts"] as const

/** Leitura que, se a sessão já tiver terminado, avisa o resto da aplicação. */
function useSessionQuery<T>(
  queryKey: readonly unknown[],
  load: (signal: AbortSignal) => Promise<T>,
) {
  const queryClient = useQueryClient()
  return useQuery({
    queryKey,
    queryFn: async ({ signal }) => {
      try {
        return await load(signal)
      } catch (error) {
        if (error instanceof ApiError && error.status === 401) {
          queryClient.setQueryData(SESSION_QUERY_KEY, null)
        }
        throw error
      }
    },
    retry: false,
    // Sem cache entre visitas: o aluno pode ter visto o conteúdo ou respondido noutro separador.
    gcTime: 0,
    staleTime: Infinity,
  })
}

/** As perguntas, nos dois idiomas: mudar de idioma a meio não perde as respostas. */
export const useQuestionnaireToAnswer = (id: number) =>
  useSessionQuery(questionnaireKey(id), (signal) => getQuestionnaire(id, signal))

/** As minhas tentativas e porque é que não posso responder agora (US_C005). */
export const useMyAttempts = (id: number) =>
  useSessionQuery(attemptsKey(id), (signal) => getMyAttempts(id, signal))

export type Submitted = {
  result: AttemptResult
  /** A tentativa já estava gravada (ex.: noutro separador): mostra-se o resultado dessa. */
  repeated: boolean
}

/** A sessão terminou a meio do questionário (30 minutos sem pedidos): sem sessão, a API
 *  recusa primeiro o token CSRF. */
export const isSessionExpired = (error: unknown) =>
  error instanceof ApiError && (error.status === 401 || error.code === "csrf_invalid")

/** Não se sabe se a API chegou a gravar: a ligação falhou ou a resposta não se percebe. */
const isUncertain = (error: unknown) => !(error instanceof ApiError) || error.status >= 500

/**
 * Submete as respostas. Quando a API recusa porque o estado mudou (409), ou quando a resposta
 * se perde pelo caminho, volta a pedir as tentativas: se esta já estiver gravada, o resultado
 * é o dela; se não, mostra-se o erro. Repetir é seguro, porque o attempt_number é o mesmo.
 */
export function useSubmitAttempt(questionnaire: QuestionnaireToAnswer) {
  const queryClient = useQueryClient()
  const { id } = questionnaire

  return useMutation({
    // Por omissão, sem rede, o pedido ficava em pausa sem dizer nada ao aluno.
    networkMode: "always",
    mutationFn: async (submission: Submission): Promise<Submitted> => {
      try {
        const result = await submitAttempt(id, submission)
        queryClient.setQueryData<MyAttempts>(attemptsKey(id), (mine) =>
          mine ? withResult(mine, result) : mine,
        )
        return { result, repeated: false }
      } catch (error) {
        if (error instanceof ApiError && error.status === 422) {
          // As perguntas mudaram entretanto: a página mostra as atuais.
          await queryClient.invalidateQueries({ queryKey: questionnaireKey(id), exact: true })
        }
        const conflict = error instanceof ApiError && error.status === 409
        if (!conflict && !isUncertain(error)) throw error

        const mine = await getMyAttempts(id).catch(() => null)
        if (!mine) throw error
        queryClient.setQueryData<MyAttempts>(attemptsKey(id), mine)
        const saved = mine.attempts.find(
          (attempt) => attempt.attempt_number === submission.attempt_number,
        )
        if (!saved) throw error
        return { result: resultFromAttempt(saved, mine, questionnaire), repeated: conflict }
      }
    },
    // O diagnóstico abre o conteúdo e o final conclui o recurso: a página do recurso e as
    // inscrições (US_C003) não podem mostrar o que tinham em cache.
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: ["training-resource", questionnaire.resource.id] })
      queryClient.invalidateQueries({ queryKey: ["my-enrollments"] })
    },
  })
}

function withResult(mine: MyAttempts, result: AttemptResult): MyAttempts {
  const { attempt_number, score, submitted_at, attempts_left } = result
  return {
    ...mine,
    attempts: [...mine.attempts, { attempt_number, score, submitted_at }],
    attempts_left,
    blocked_reason: attempts_left === 0 ? "no_attempts_left" : null,
  }
}
