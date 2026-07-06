// src/services/response-validator.ts
// Harness de código (determinístico) que complementa o que o prompt faz de forma
// probabilística. Ver AGENTS.md / typescript-conventions: Zod, pino, sem `any`.
//
// Versão pós code-review — ver code-review.md para o histórico do que foi
// encontrado na primeira versão gerada com o Copilot e corrigido aqui.

import {
  structuredResponseSchema,
  SAFE_FALLBACK_ANSWER,
  type ValidatorResult,
} from "./types.js";
import { logger } from "../shared/logger.js";

/** Aceita "carga perigosa" / "cargas perigosas", com ou sem acento (F3). */
const DANGEROUS_CARGO_PATTERN = /carga(s)?\s+perigosa(s)?/i;

/**
 * Cobre variações morfológicas de "devolução": devolução, devolucao, devolver,
 * devolvida, devolvido, devolvê-la etc. (F3 — a v1 só batia com "devolução" literal).
 */
const RETURN_MENTION_PATTERN = /devolu[çc][aã]o|devolv/i;

/**
 * Detecta a negativa exigida pela POL-001 §3.2 quando carga perigosa e devolução
 * aparecem juntas. Procura "não" seguido, numa janela curta, de um termo de
 * devolução/elegibilidade — não apenas a palavra "não" isolada em qualquer parte
 * da frase (F3 — evitaria falso-negativo em respostas longas com "não" solto).
 */
const NEGATION_NEAR_RETURN_PATTERN = /\bn[aã]o\b[^.!?]{0,60}(devolu[çc][aã]o|devolv|eleg[ií]ve)/i;

function reject(reason: string): ValidatorResult {
  logger.warn({ reason }, "resposta rejeitada pelo response-validator");
  return {
    status: "rejected",
    rejectionReason: reason,
    response: { answer: SAFE_FALLBACK_ANSWER, source_document: null, confidence_score: 0 },
  };
}

/**
 * Valida o structured output do modelo contra o schema Zod e aplica os 2
 * guardrails determinísticos do exercício. Não lança — sempre retorna um
 * resultado seguro para o caller decidir o que fazer.
 */
export function validateStructuredResponse(raw: unknown): ValidatorResult {
  const parsed = structuredResponseSchema.safeParse(raw);
  if (!parsed.success) {
    return reject(
      `schema inválido: ${parsed.error.issues.map((issue) => issue.message).join("; ")}`,
    );
  }

  const response = parsed.data;

  // Guardrail 1 — source_document é obrigatório.
  // Exceção deliberada (F2 do code review): `source_document: null` só é aceito
  // quando o modelo reconhece explicitamente que não sabe (confidence_score baixo).
  // `null` com confiança alta é tratado como "o modelo esqueceu de citar a fonte"
  // e é rejeitado — sem essa distinção o guardrail bloquearia respostas legítimas
  // de abstenção (ex.: "tier Platinum não existe na documentação").
  if (response.source_document === null && response.confidence_score >= 0.5) {
    return reject(
      "guardrail 1: source_document ausente com confidence_score alto (não é uma abstenção reconhecida)",
    );
  }

  // Guardrail 2 — carga perigosa + devolução só pode aparecer junto da negativa
  // (POL-001 §3.2: cargas perigosas classes 1-6 da ANTT NÃO são elegíveis para
  // devolução pelo processo padrão).
  const mentionsDangerousCargo = DANGEROUS_CARGO_PATTERN.test(response.answer);
  const mentionsReturn = RETURN_MENTION_PATTERN.test(response.answer);
  if (mentionsDangerousCargo && mentionsReturn) {
    const hasNegation = NEGATION_NEAR_RETURN_PATTERN.test(response.answer);
    if (!hasNegation) {
      return reject(
        "guardrail 2: menciona carga perigosa + devolução sem a negativa explícita exigida pela POL-001 §3.2",
      );
    }
  }

  return { status: "ok", response };
}
