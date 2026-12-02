/**
 * Códigos de erro do login (US_B011). As credenciais erradas têm sempre a mesma
 * resposta, para não revelar se o email existe. O motivo de uma conta não ativa
 * só é dado quando a palavra-passe está certa.
 */
export const LOGIN_ERROR_CODES = {
  invalidCredentials: "invalid_credentials",
  emailNotVerified: "email_not_verified",
  consentPending: "consent_pending",
  accountSuspended: "account_suspended",
  accountDeactivated: "account_deactivated",
  tooManyAttempts: "too_many_attempts",
} as const
