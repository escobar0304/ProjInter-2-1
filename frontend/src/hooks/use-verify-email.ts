"use client"

import { useMutation } from "@tanstack/react-query"

import { verifyEmail } from "@/lib/auth"

/** Email Verification (UC04) com o token do link. O token só pode ser usado uma vez. */
export function useVerifyEmail() {
  return useMutation({ mutationFn: verifyEmail })
}
