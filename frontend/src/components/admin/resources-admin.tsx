"use client"

import { Pencil, Plus, Search, Trash2 } from "lucide-react"
import Link from "next/link"
import { useDeferredValue, useState } from "react"

import { AdminHeading } from "@/components/admin/admin-shell"
import { ConfirmDialog } from "@/components/admin/confirm-dialog"
import { Feedback } from "@/components/admin/fields"
import { StatusBadge } from "@/components/admin/status-badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { NativeSelect } from "@/components/ui/native-select"
import { useAdminHealthAreas, useAdminResources, useRemoveResource } from "@/hooks/use-admin"
import {
  RESOURCE_TYPES,
  STATUSES,
  removalMessage,
  typeLabel,
  type ResourceFilters,
  type ResourceSummary,
} from "@/lib/admin"
import { ApiError } from "@/lib/api"

const dateFormat = new Intl.DateTimeFormat("pt-PT", {
  dateStyle: "medium",
  timeZone: "Europe/Lisbon",
})

/** Lista dos recursos formativos, com pesquisa e filtros (UC32, RF26). */
export function ResourcesAdmin() {
  const [filters, setFilters] = useState<Required<ResourceFilters>>({
    q: "",
    status: "",
    type: "",
    health_area_id: "",
  })
  // A pesquisa espera que se acabe de escrever, para não fazer um pedido por tecla.
  const deferredFilters = useDeferredValue(filters)
  const { data, isPending, isError, refetch, isFetching } = useAdminResources(deferredFilters)
  const areas = useAdminHealthAreas()
  const remove = useRemoveResource()
  const [feedback, setFeedback] = useState({ text: "", error: false })

  const areaName = (id: number) =>
    areas.data?.find((area) => area.id === id)?.translations.pt?.title ?? `Área ${id}`

  function change(field: keyof ResourceFilters, value: string) {
    setFilters((current) => ({ ...current, [field]: value }))
  }

  function handleRemove(resource: ResourceSummary) {
    remove.mutate(resource.id, {
      onSuccess: (removal) =>
        setFeedback({ text: removalMessage(removal, resource.name), error: false }),
      onError: (error) =>
        setFeedback({
          text: error instanceof ApiError ? error.message : "Não foi possível remover.",
          error: true,
        }),
    })
  }

  return (
    <>
      <AdminHeading
        title="Recursos formativos"
        description="Workshops e webinars, com os níveis e os materiais de apoio."
        action={
          <Button asChild>
            <Link href="/admin/recursos/editar">
              <Plus aria-hidden="true" />
              Novo recurso
            </Link>
          </Button>
        }
      />

      <form
        role="search"
        aria-label="Filtrar recursos"
        onSubmit={(event) => event.preventDefault()}
        className="mb-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-4"
      >
        <div className="grid gap-2 sm:col-span-2 lg:col-span-1">
          <Label htmlFor="filtro-q">Pesquisar</Label>
          <div className="relative">
            <Search
              className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground"
              aria-hidden="true"
            />
            <Input
              id="filtro-q"
              type="search"
              className="h-10 pl-9"
              placeholder="Nome do recurso"
              value={filters.q}
              onChange={(event) => change("q", event.target.value)}
            />
          </div>
        </div>
        <div className="grid gap-2">
          <Label htmlFor="filtro-area">Área de saúde</Label>
          <NativeSelect
            id="filtro-area"
            className="h-10"
            value={filters.health_area_id}
            onChange={(event) => change("health_area_id", event.target.value)}
          >
            <option value="">Todas</option>
            {areas.data?.map((area) => (
              <option key={area.id} value={String(area.id)}>
                {area.translations.pt?.title ?? `Área ${area.id}`}
              </option>
            ))}
          </NativeSelect>
        </div>
        <div className="grid gap-2">
          <Label htmlFor="filtro-tipo">Tipo</Label>
          <NativeSelect
            id="filtro-tipo"
            className="h-10"
            value={filters.type}
            onChange={(event) => change("type", event.target.value)}
          >
            <option value="">Todos</option>
            {RESOURCE_TYPES.map((type) => (
              <option key={type.value} value={type.value}>
                {type.label}
              </option>
            ))}
          </NativeSelect>
        </div>
        <div className="grid gap-2">
          <Label htmlFor="filtro-estado">Estado</Label>
          <NativeSelect
            id="filtro-estado"
            className="h-10"
            value={filters.status}
            onChange={(event) => change("status", event.target.value)}
          >
            <option value="">Todos</option>
            {STATUSES.map((status) => (
              <option key={status.value} value={status.value}>
                {status.label}
              </option>
            ))}
          </NativeSelect>
        </div>
      </form>

      <div className="grid gap-4" aria-busy={isFetching}>
        <Feedback message={feedback.text} error={feedback.error} />
        {isPending ? <p role="status">A carregar os recursos…</p> : null}
        {isError ? (
          <div role="alert" className="grid justify-items-start gap-3">
            <p>Não foi possível carregar os recursos.</p>
            <Button onClick={() => refetch()}>Tentar novamente</Button>
          </div>
        ) : null}
        {data ? (
          <p role="status" className="text-sm text-muted-foreground">
            {data.length === 1 ? "1 recurso" : `${data.length} recursos`}
          </p>
        ) : null}
        {data && data.length > 0 ? (
          <ul className="grid gap-3">
            {data.map((resource) => (
              <li key={resource.id}>
                <Card className="py-4">
                  <CardContent className="flex flex-wrap items-center gap-x-4 gap-y-2">
                    <div className="min-w-0 flex-1 basis-56">
                      <p className="font-medium break-words">{resource.name}</p>
                      <p className="text-sm text-muted-foreground">
                        {typeLabel(resource.type)} · {areaName(resource.health_area_id)} ·{" "}
                        {resource.level_count === 1 ? "1 nível" : `${resource.level_count} níveis`}{" "}
                        ·{" "}
                        {resource.enrollment_count === 1
                          ? "1 inscrição"
                          : `${resource.enrollment_count} inscrições`}{" "}
                        · alterado a {dateFormat.format(new Date(resource.updated_at))}
                      </p>
                    </div>
                    <StatusBadge status={resource.status} />
                    <div className="flex gap-1">
                      <Button variant="ghost" size="sm" asChild>
                        <Link href={`/admin/recursos/editar?id=${resource.id}`}>
                          <Pencil aria-hidden="true" />
                          Editar<span className="sr-only"> {resource.name}</span>
                        </Link>
                      </Button>
                      <ConfirmDialog
                        title={`Remover «${resource.name}»?`}
                        description={
                          resource.enrollment_count > 0
                            ? "Este recurso tem inscrições: vai ser arquivado em vez de apagado, para os alunos não perderem o histórico."
                            : "O recurso vai ser apagado, com os níveis e os materiais."
                        }
                        onConfirm={() => handleRemove(resource)}
                        trigger={
                          <Button variant="ghost" size="sm" className="text-destructive">
                            <Trash2 aria-hidden="true" />
                            Remover<span className="sr-only"> {resource.name}</span>
                          </Button>
                        }
                      />
                    </div>
                  </CardContent>
                </Card>
              </li>
            ))}
          </ul>
        ) : null}
        {data?.length === 0 ? <p>Nenhum recurso corresponde aos filtros.</p> : null}
      </div>
    </>
  )
}
