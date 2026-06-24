import { queryRequestSchema, type QueryRequest } from "../../shared/types";

/** Detalhe de um campo que falhou na validação. */
export interface FieldError {
  field: string;
  message: string;
}

/** Corpo de erro retornado em caso de input inválido (HTTP 400). */
export interface ValidationErrorBody {
  error: string;
  details: FieldError[];
}

export type ValidationResult =
  | { success: true; data: QueryRequest }
  | { success: false; error: ValidationErrorBody };

/**
 * Valida o corpo (desconhecido) de POST /api/query contra o schema Zod.
 * Não lança: retorna um resultado discriminado para o handler decidir o status.
 */
export function validateQueryRequest(input: unknown): ValidationResult {
  const parsed = queryRequestSchema.safeParse(input);

  if (parsed.success) {
    return { success: true, data: parsed.data };
  }

  return {
    success: false,
    error: {
      error: "Invalid request body",
      details: parsed.error.issues.map((issue) => ({
        field: issue.path.join(".") || "(root)",
        message: issue.message,
      })),
    },
  };
}
