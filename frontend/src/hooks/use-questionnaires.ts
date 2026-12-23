"use client"

import { useQuery, useQueryClient } from "@tanstack/react-query"

import { useAdminMutation } from "@/hooks/use-admin"
import { ApiError } from "@/lib/api"
import {
  createQuestion,
  createQuestionnaire,
  listQuestionnaires,
  moveQuestion,
  removeQuestion,
  removeQuestionnaire,
  setQuestionnaireStatus,
  updateQuestion,
  updateQuestionnaire,
  type QuestionFormValues,
  type Questionnaire,
  type QuestionnaireFormValues,
  type QuestionnaireType,
} from "@/lib/questionnaires"

const listKey = (resourceId: number) => ["admin", "questionnaires", resourceId] as const

export function useQuestionnaires(resourceId: number) {
  return useQuery({
    queryKey: listKey(resourceId),
    queryFn: ({ signal }) => listQuestionnaires(resourceId, signal),
    retry: false,
  })
}

/** A API recusou porque os dados mudaram desde que a página os carregou. */
const isOutdated = (error: unknown) =>
  error instanceof ApiError &&
  (error.status === 404 ||
    error.status === 409 ||
    // Uma opção da pergunta foi apagada por outra pessoa.
    /^options\.\d+\.id$/.test(error.field ?? ""))

/**
 * Alteração a um questionário. Em caso de sucesso, atualiza a cache sem novo pedido. Se a API
 * recusar porque os dados mudaram entretanto (ex.: já há tentativas), volta a pedir a lista.
 */
function useListMutation<TArgs, TResult>(
  resourceId: number,
  mutationFn: (args: TArgs) => Promise<TResult>,
  apply: (list: Questionnaire[], result: TResult) => Questionnaire[],
) {
  const queryClient = useQueryClient()
  const queryKey = listKey(resourceId)
  return useAdminMutation(
    async (args: TArgs) => {
      try {
        return await mutationFn(args)
      } catch (error) {
        if (isOutdated(error)) queryClient.invalidateQueries({ queryKey })
        throw error
      }
    },
    [],
    (result) =>
      queryClient.setQueryData<Questionnaire[]>(queryKey, (list = []) => apply(list, result)),
  )
}

function useQuestionnaireMutation<TArgs>(
  resourceId: number,
  mutationFn: (args: TArgs) => Promise<Questionnaire>,
) {
  return useListMutation(resourceId, mutationFn, (list, saved) => [
    ...list.filter((item) => item.id !== saved.id),
    saved,
  ])
}

export function useSaveQuestionnaire(resourceId: number, type: QuestionnaireType["value"]) {
  return useQuestionnaireMutation(
    resourceId,
    ({ values, id }: { values: QuestionnaireFormValues; id?: number }) =>
      id ? updateQuestionnaire(id, values) : createQuestionnaire(resourceId, type, values),
  )
}

export function useSetQuestionnaireStatus(resourceId: number) {
  return useQuestionnaireMutation(
    resourceId,
    ({ id, status }: { id: number; status: Questionnaire["status"] }) =>
      setQuestionnaireStatus(id, status),
  )
}

export function useRemoveQuestionnaire(resourceId: number) {
  return useListMutation(resourceId, removeQuestionnaire, (list, removal) =>
    list.filter((item) => item.id !== removal.id),
  )
}

export function useSaveQuestion(resourceId: number, questionnaireId: number) {
  return useQuestionnaireMutation(
    resourceId,
    ({ values, id }: { values: QuestionFormValues; id?: number }) =>
      id ? updateQuestion(id, values) : createQuestion(questionnaireId, values),
  )
}

export function useMoveQuestion(resourceId: number) {
  return useQuestionnaireMutation(
    resourceId,
    ({ id, position }: { id: number; position: number }) => moveQuestion(id, position),
  )
}

export function useRemoveQuestion(resourceId: number) {
  return useQuestionnaireMutation(resourceId, removeQuestion)
}
