"use client"

import { ChevronLeft, ChevronRight, Search, UserCog, X } from "lucide-react"
import { useDeferredValue, useState, type FormEvent } from "react"

import { AdminHeading } from "@/components/admin/admin-shell"
import { ConfirmDialog } from "@/components/admin/confirm-dialog"
import { Feedback, SelectField, TextField } from "@/components/admin/fields"
import { FormField } from "@/components/auth/form-field"
import { Button } from "@/components/ui/button"
import { Card, CardContent } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { NativeSelect } from "@/components/ui/native-select"
import { useAccounts, useUpdateAccount } from "@/hooks/use-admin"
import { useI18n } from "@/hooks/use-i18n"
import { useSession } from "@/hooks/use-session"
import {
  ACCOUNT_STATUSES,
  ADULT_AGE,
  CONSENT_STATUSES,
  ROLES,
  SETTABLE_STATUSES,
  ageOn,
  label,
  type Account,
  type AccountChanges,
  type AccountFilters,
  type AccountStatus,
  type Role,
} from "@/lib/accounts"
import { ApiError } from "@/lib/api"
import { cn } from "@/lib/utils"

const statusStyles: Record<AccountStatus, string> = {
  pending_verification: "bg-warning-surface text-warning",
  pending_consent: "bg-warning-surface text-warning",
  active: "bg-success-surface text-success",
  suspended: "bg-destructive/10 text-destructive",
  deactivated: "bg-muted text-muted-foreground",
}

/** Contas da plataforma, com pesquisa, filtros e alterações (UC46, UC47; RF33, RF35, RF48). */
export function UsersAdmin() {
  const [filters, setFilters] = useState<Required<AccountFilters>>({
    search: "",
    role: "",
    status: "",
    page: 1,
  })
  // A pesquisa espera que se acabe de escrever, para não fazer um pedido por tecla.
  const deferredFilters = useDeferredValue(filters)
  const { data, isPending, isError, refetch, isFetching } = useAccounts(deferredFilters)
  const [editing, setEditing] = useState<number | null>(null)
  const [feedback, setFeedback] = useState("")
  const { t, tr } = useI18n()

  function change(field: "search" | "role" | "status", value: string) {
    setFilters((current) => ({ ...current, [field]: value, page: 1 }))
  }

  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1

  return (
    <>
      <AdminHeading
        title={t("Utilizadores")}
        description={t("As contas da plataforma: perfil de acesso, estado e data de nascimento.")}
      />

      <form
        role="search"
        aria-label={t("Filtrar utilizadores")}
        onSubmit={(event) => event.preventDefault()}
        className="mb-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3"
      >
        <div className="grid gap-2 sm:col-span-2 lg:col-span-1">
          <Label htmlFor="filtro-pesquisa">{t("Pesquisar")}</Label>
          <div className="relative">
            <Search
              className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted-foreground"
              aria-hidden="true"
            />
            <Input
              id="filtro-pesquisa"
              type="search"
              className="h-10 pl-9"
              placeholder={t("Nome ou email")}
              value={filters.search}
              onChange={(event) => change("search", event.target.value)}
            />
          </div>
        </div>
        <div className="grid gap-2">
          <Label htmlFor="filtro-perfil">{t("Perfil de acesso")}</Label>
          <NativeSelect
            id="filtro-perfil"
            className="h-10"
            value={filters.role}
            onChange={(event) => change("role", event.target.value)}
          >
            <option value="">{t("Todos")}</option>
            {ROLES.map((role) => (
              <option key={role.value} value={role.value}>
                {tr(role.label)}
              </option>
            ))}
          </NativeSelect>
        </div>
        <div className="grid gap-2">
          <Label htmlFor="filtro-estado">{t("Estado")}</Label>
          <NativeSelect
            id="filtro-estado"
            className="h-10"
            value={filters.status}
            onChange={(event) => change("status", event.target.value)}
          >
            <option value="">{t("Todos")}</option>
            {ACCOUNT_STATUSES.map((status) => (
              <option key={status.value} value={status.value}>
                {tr(status.label)}
              </option>
            ))}
          </NativeSelect>
        </div>
      </form>

      <div className="grid gap-4" aria-busy={isFetching}>
        <Feedback message={feedback} />
        {isPending ? <p role="status">{t("A carregar os utilizadores…")}</p> : null}
        {isError ? (
          <div role="alert" className="grid justify-items-start gap-3">
            <p>{t("Não foi possível carregar os utilizadores.")}</p>
            <Button onClick={() => refetch()}>{t("Tentar novamente")}</Button>
          </div>
        ) : null}
        {data ? (
          <p role="status" className="text-sm text-muted-foreground">
            {data.total === 1 ? t("1 conta") : t("{count} contas", { count: data.total })}
          </p>
        ) : null}
        {data && data.items.length > 0 ? (
          <ul className="grid gap-3">
            {data.items.map((account) => (
              <li key={account.id}>
                <AccountCard
                  account={account}
                  editing={editing === account.id}
                  onEdit={() => {
                    setFeedback("")
                    setEditing(editing === account.id ? null : account.id)
                  }}
                  onSaved={(saved) => {
                    setEditing(null)
                    setFeedback(t("Conta de {name} atualizada.", { name: saved.name }))
                  }}
                />
              </li>
            ))}
          </ul>
        ) : null}
        {data?.total === 0 ? <p>{t("Nenhuma conta corresponde aos filtros.")}</p> : null}
        {data && pages > 1 ? (
          <nav aria-label={t("Páginas")} className="flex flex-wrap items-center gap-3">
            <Button
              variant="outline"
              size="sm"
              disabled={filters.page <= 1}
              onClick={() => setFilters((current) => ({ ...current, page: current.page - 1 }))}
            >
              <ChevronLeft aria-hidden="true" />
              {t("Anterior")}
            </Button>
            <p className="text-sm text-muted-foreground">
              {t("Página {page} de {pages}", { page: filters.page, pages })}
            </p>
            <Button
              variant="outline"
              size="sm"
              disabled={filters.page >= pages}
              onClick={() => setFilters((current) => ({ ...current, page: current.page + 1 }))}
            >
              {t("Seguinte")}
              <ChevronRight aria-hidden="true" />
            </Button>
          </nav>
        ) : null}
      </div>
    </>
  )
}

function AccountCard({
  account,
  editing,
  onEdit,
  onSaved,
}: {
  account: Account
  editing: boolean
  onEdit: () => void
  onSaved: (account: Account) => void
}) {
  const { user } = useSession()
  const { t, tr, locale } = useI18n()
  const own = user?.id === account.id
  const dateFormat = new Intl.DateTimeFormat(locale, { dateStyle: "medium", timeZone: "UTC" })
  const dateTimeFormat = new Intl.DateTimeFormat(locale, {
    dateStyle: "medium",
    timeZone: "Europe/Lisbon",
  })

  const details = [
    tr(label(ROLES, account.role)),
    t("nascimento: {date}", { date: dateFormat.format(new Date(account.birth_date)) }) +
      (account.is_minor ? ` (${t("menor")})` : ""),
    account.school_year ? t("{year}.º ano", { year: account.school_year }) : null,
    account.consent_status ? tr(label(CONSENT_STATUSES, account.consent_status)) : null,
    account.email_verified ? null : t("email por confirmar"),
    account.last_login_at
      ? t("última entrada a {date}", {
          date: dateTimeFormat.format(new Date(account.last_login_at)),
        })
      : t("nunca entrou"),
  ].filter(Boolean)

  return (
    <Card className="py-4">
      <CardContent className="grid gap-4">
        <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
          <div className="min-w-0 flex-1 basis-56">
            <p className="font-medium break-words">
              {account.name}
              {own ? (
                <span className="ml-2 text-sm font-normal text-muted-foreground">
                  {t("(a tua conta)")}
                </span>
              ) : null}
            </p>
            <p className="text-sm break-all text-muted-foreground">{account.email}</p>
            <p className="text-sm text-muted-foreground">{details.join(" · ")}</p>
          </div>
          <span
            className={cn(
              "inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium",
              statusStyles[account.status],
            )}
          >
            {tr(label(ACCOUNT_STATUSES, account.status))}
          </span>
          {own ? null : (
            <Button variant="ghost" size="sm" aria-expanded={editing} onClick={onEdit}>
              {editing ? <X aria-hidden="true" /> : <UserCog aria-hidden="true" />}
              {editing ? t("Fechar") : t("Alterar")}
              <span className="sr-only"> {account.name}</span>
            </Button>
          )}
        </div>
        {editing ? <AccountForm account={account} onSaved={onSaved} /> : null}
      </CardContent>
    </Card>
  )
}

function AccountForm({ account, onSaved }: { account: Account; onSaved: (a: Account) => void }) {
  const { t, tr } = useI18n()
  const update = useUpdateAccount()
  const [role, setRole] = useState<Role>(account.role)
  const [status, setStatus] = useState<AccountStatus>(account.status)
  const [birthDate, setBirthDate] = useState(account.birth_date)
  const [guardianEmail, setGuardianEmail] = useState("")
  const [error, setError] = useState<{ message: string; field?: string | null } | null>(null)

  const changes: AccountChanges = {}
  if (role !== account.role) changes.role = role
  if (
    status !== account.status &&
    status !== "pending_verification" &&
    status !== "pending_consent"
  )
    changes.status = status
  if (birthDate && birthDate !== account.birth_date) changes.birth_date = birthDate
  // RF48: uma data que torna o aluno menor precisa do email do encarregado, se ainda não
  // houver um pedido em aberto ou uma autorização aceite.
  const becomesMinor =
    changes.birth_date !== undefined &&
    ageOn(changes.birth_date) < ADULT_AGE &&
    account.consent_status !== "pending" &&
    account.consent_status !== "accepted"
  if (becomesMinor && guardianEmail.trim()) changes.guardian_email = guardianEmail.trim()
  const hasChanges = Object.keys(changes).some((key) => key !== "guardian_email")

  const statusOptions = ACCOUNT_STATUSES.filter(
    (option) =>
      (SETTABLE_STATUSES as readonly string[]).includes(option.value) ||
      option.value === account.status,
  )

  const summary = [
    changes.role ? t("O perfil passa a {role}.", { role: tr(label(ROLES, changes.role)) }) : null,
    changes.status
      ? t("O estado passa a {status}.", { status: tr(label(ACCOUNT_STATUSES, changes.status)) })
      : null,
    changes.status && changes.status !== "active" && account.status === "active"
      ? t("A sessão aberta desta conta termina.")
      : null,
    changes.birth_date ? t("A data de nascimento é corrigida.") : null,
    becomesMinor
      ? t(
          "Com a nova data, o aluno é menor: enviamos o pedido de autorização ao encarregado e a conta fica à espera da resposta.",
        )
      : null,
  ].filter(Boolean)

  function submit(event?: FormEvent) {
    event?.preventDefault()
    setError(null)
    update.mutate(
      { id: account.id, changes },
      {
        onSuccess: onSaved,
        onError: (failure) =>
          setError(
            failure instanceof ApiError
              ? { message: failure.message, field: failure.field }
              : { message: "Não foi possível guardar. Tenta novamente." },
          ),
      },
    )
  }

  const fieldError = (field: string) =>
    error && error.field === field ? tr(error.message) : undefined
  const formError =
    error && !["role", "status", "birth_date", "guardian_email"].includes(error.field ?? "")
      ? error.message
      : ""

  return (
    <form
      onSubmit={(event) => event.preventDefault()}
      aria-label={t("Alterar a conta de {name}", { name: account.name })}
      className="grid gap-4 border-t pt-4 sm:grid-cols-2"
    >
      <SelectField
        id={`perfil-${account.id}`}
        label="Perfil de acesso"
        value={role}
        onChange={(value) => setRole(value as Role)}
        options={ROLES}
        error={fieldError("role")}
      />
      <SelectField
        id={`estado-${account.id}`}
        label="Estado"
        value={status}
        onChange={(value) => setStatus(value as AccountStatus)}
        options={statusOptions}
        error={fieldError("status")}
        help={t(
          "Uma conta só fica ativa com o email confirmado e, se for de um menor, com a autorização do encarregado.",
        )}
      />
      <FormField
        id={`nascimento-${account.id}`}
        label={t("Data de nascimento")}
        error={fieldError("birth_date")}
        help={t("Corrige um erro no registo. Só o Administrador pode alterá-la.")}
      >
        {(control) => (
          <Input
            {...control}
            type="date"
            className="h-10"
            value={birthDate}
            onChange={(event) => setBirthDate(event.target.value)}
          />
        )}
      </FormField>
      {becomesMinor ? (
        <TextField
          id={`encarregado-${account.id}`}
          label="Email do encarregado de educação"
          value={guardianEmail}
          onChange={setGuardianEmail}
          error={fieldError("guardian_email")}
          help={t("Recebe o pedido de autorização por email.")}
        />
      ) : null}
      <div className="grid gap-3 sm:col-span-2">
        <Feedback message={formError} error />
        <div className="flex flex-wrap gap-2">
          <ConfirmDialog
            title={t("Alterar a conta de {name}?", { name: account.name })}
            description={
              <span className="grid gap-1">
                {summary.map((line) => (
                  <span key={line}>{line}</span>
                ))}
                <span>{t("A alteração fica registada na auditoria.")}</span>
              </span>
            }
            confirmLabel={t("Guardar")}
            destructive={false}
            onConfirm={() => submit()}
            trigger={
              <Button type="button" disabled={!hasChanges || update.isPending}>
                {update.isPending ? t("A guardar…") : t("Guardar alterações")}
              </Button>
            }
          />
        </div>
      </div>
    </form>
  )
}
