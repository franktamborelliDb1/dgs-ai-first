import { z } from "zod";

/**
 * Tiers de cliente reconhecidos pela NovaTech (ver SLA-2024, seção 1).
 * Não existem outros tiers além destes três (guardrail de produto).
 */
export const clientTierSchema = z.enum(["Gold", "Silver", "Standard"]);
export type ClientTier = z.infer<typeof clientTierSchema>;

/**
 * Contrato do corpo de POST /api/query.
 * Única fonte de validação do input (ver validator.ts). Tipos derivam do schema.
 */
export const queryRequestSchema = z.object({
  question: z
    .string()
    .trim()
    .min(1, "question não pode ser vazia")
    .max(1000, "question excede o limite de 1000 caracteres"),
  clientTier: clientTierSchema.optional(),
  conversationId: z.string().min(1).optional(),
});
export type QueryRequest = z.infer<typeof queryRequestSchema>;

/**
 * Resposta final do endpoint. Preenchida pela QE-06 (orquestração RAG).
 * `source_document` é obrigatório por guardrail de produto.
 */
export interface QueryResponse {
  answer: string;
  source_document: string;
  confidence: "high" | "low";
}
