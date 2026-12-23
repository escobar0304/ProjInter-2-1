"use client"

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query"

import { SESSION_QUERY_KEY } from "@/hooks/use-session"
import {
  listAccounts,
  updateAccount,
  type AccountChanges,
  type AccountFilters,
} from "@/lib/accounts"
import { ApiError } from "@/lib/api"
import {
  addMaterial,
  getResource,
  listCategories,
  listHealthAreas,
  listResources,
  moveLevel,
  removeCategory,
  removeHealthArea,
  removeLevel,
  removeMaterial,
  removeResource,
  saveCategory,
  saveHealthArea,
  saveLevel,
  saveResource,
  type CategoryFormValues,
  type HealthAreaFormValues,
  type LevelFormValues,
  type MaterialFormValues,
  type Resource,
  type ResourceFilters,
  type ResourceFormValues,
} from "@/lib/admin"

/** Chaves da cache do backoffice: uma alteração invalida as listas que a mostram. */
const KEYS = {
  areas: ["admin", "health-areas"] as const,
  categories: ["admin", "categories"] as const,
  resources: ["admin", "resources"] as const,
  resource: (id: number) => ["admin", "resource", id] as const,
  accounts: ["admin", "accounts"] as const,
}

/** Sessão terminada a meio (401): volta ao estado de convidado e a página pede o login. */
function useOnSessionLost() {
  const queryClient = useQueryClient()
  return (error: unknown) => {
    if (error instanceof ApiError && error.status === 401) {
      queryClient.setQueryData(SESSION_QUERY_KEY, null)
    }
  }
}

export function useAdminMutation<TArgs, TResult>(
  mutationFn: (args: TArgs) => Promise<TResult>,
  invalidate: readonly (readonly unknown[])[],
  onSuccess?: (result: TResult) => void,
) {
  const queryClient = useQueryClient()
  const onSessionLost = useOnSessionLost()
  return useMutation({
    mutationFn,
    onSuccess: (result) => {
      onSuccess?.(result)
      for (const queryKey of invalidate) queryClient.invalidateQueries({ queryKey })
    },
    onError: onSessionLost,
  })
}

export function useAdminHealthAreas() {
  return useQuery({ queryKey: KEYS.areas, queryFn: ({ signal }) => listHealthAreas(signal) })
}

export function useSaveHealthArea() {
  return useAdminMutation(
    ({ values, id }: { values: HealthAreaFormValues; id?: number }) => saveHealthArea(values, id),
    [KEYS.areas, ["health-areas"]],
  )
}

export function useRemoveHealthArea() {
  return useAdminMutation(removeHealthArea, [KEYS.areas, KEYS.resources, ["health-areas"]])
}

export function useAdminCategories() {
  return useQuery({ queryKey: KEYS.categories, queryFn: ({ signal }) => listCategories(signal) })
}

export function useSaveCategory() {
  return useAdminMutation(
    ({ values, id }: { values: CategoryFormValues; id?: number }) => saveCategory(values, id),
    [KEYS.categories],
  )
}

export function useRemoveCategory() {
  return useAdminMutation(removeCategory, [KEYS.categories])
}

export function useAdminResources(filters: ResourceFilters) {
  return useQuery({
    queryKey: [...KEYS.resources, filters],
    queryFn: ({ signal }) => listResources(filters, signal),
    placeholderData: (previous) => previous,
  })
}

export function useAdminResource(id: number | null) {
  return useQuery({
    queryKey: KEYS.resource(id ?? 0),
    queryFn: ({ signal }) => getResource(id as number, signal),
    enabled: id !== null,
    retry: false,
  })
}

/** As alterações a um recurso devolvem-no completo: atualiza a cache sem novo pedido. */
function useResourceMutation<TArgs>(mutationFn: (args: TArgs) => Promise<Resource>) {
  const queryClient = useQueryClient()
  return useAdminMutation(mutationFn, [KEYS.resources, KEYS.areas], (resource) =>
    queryClient.setQueryData(KEYS.resource(resource.id), resource),
  )
}

export function useSaveResource() {
  return useResourceMutation(({ values, id }: { values: ResourceFormValues; id?: number }) =>
    saveResource(values, id),
  )
}

export function useRemoveResource() {
  return useAdminMutation(removeResource, [KEYS.resources, KEYS.areas])
}

export function useSaveLevel(resourceId: number) {
  return useResourceMutation(({ values, id }: { values: LevelFormValues; id?: number }) =>
    saveLevel(resourceId, values, id),
  )
}

export function useMoveLevel() {
  return useResourceMutation(({ id, position }: { id: number; position: number }) =>
    moveLevel(id, position),
  )
}

export function useRemoveLevel() {
  return useResourceMutation(removeLevel)
}

export function useAddMaterial(resourceId: number) {
  return useResourceMutation((values: MaterialFormValues) => addMaterial(resourceId, values))
}

export function useRemoveMaterial() {
  return useResourceMutation(removeMaterial)
}

// --- Contas (US_C011) ---------------------------------------------------------------

export function useAccounts(filters: AccountFilters, enabled = true) {
  return useQuery({
    queryKey: [...KEYS.accounts, filters],
    queryFn: ({ signal }) => listAccounts(filters, signal),
    placeholderData: (previous) => previous,
    enabled,
  })
}

export function useUpdateAccount() {
  return useAdminMutation(
    ({ id, changes }: { id: number; changes: AccountChanges }) => updateAccount(id, changes),
    [KEYS.accounts],
  )
}
