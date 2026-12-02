"use client"

import { useMutation } from "@tanstack/react-query"

import { registerUser } from "@/lib/auth"

/** Registo de um novo User (UC01). Os erros chegam como ApiError, com o campo em causa. */
export function useRegister() {
  return useMutation({ mutationFn: registerUser })
}
