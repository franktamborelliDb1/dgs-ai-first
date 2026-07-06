import { z } from "zod";

/**
 * Identificadores curtos dos documentos válidos da NovaTech (ver Anexo A / Anexo C).
 * A fonte citada pelo assistente DEVE ser um destes, ou `null` quando o próprio
 * modelo reconhece explicitamente que não encontrou fonte (ver guardrail 1 em
 * response-validator.ts — `null` não é sinônimo de "esqueceu de citar").
 */
export const validSourceDocumentSchema = z.enum([
  "POL-001",
  "PROC-042",
  "PROC-042-v2",
  "SLA-2024",
  "FAQ-Atendimento",
]);
export type ValidSourceDocument = z.infer<typeof validSourceDocumentSchema>;

/**
 * Structured output do assistente (ver cenário 3 — "Structured Outputs").
 * `.strict()`: campos extras retornados pelo modelo são REJEITADOS, não
 * descartados em silêncio (achado do code review — ver code-review.md, F1).
 */
export const structuredResponseSchema = z
  .object({
    answer: z.string().trim().min(1, "answer não pode ser vazia"),
    source_document: validSourceDocumentSchema.nullable(),
    confidence_score: z.number().min(0, "confidence_score não pode ser negativo").max(1, "confidence_score não pode exceder 1"),
  })
  .strict();
export type StructuredResponse = z.infer<typeof structuredResponseSchema>;

/** Resposta segura padrão retornada quando o validator rejeita o output do modelo. */
export const SAFE_FALLBACK_ANSWER =
  "Não tenho certeza suficiente para responder com segurança. Vou encaminhar sua pergunta para um atendente humano.";

export interface SafeFallbackResponse {
  answer: string;
  source_document: null;
  confidence_score: 0;
}

export type ValidatorResult =
  | { status: "ok"; response: StructuredResponse }
  | { status: "rejected"; response: SafeFallbackResponse; rejectionReason: string };
