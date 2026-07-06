import { describe, expect, it } from "vitest";
import { validateStructuredResponse } from "../../response-validator.js";

describe("validateStructuredResponse — schema", () => {
  it("aceita um structured output válido", () => {
    const result = validateStructuredResponse({
      answer: "O prazo é de 7 dias úteis após o recebimento.",
      source_document: "POL-001",
      confidence_score: 0.95,
    });
    expect(result.status).toBe("ok");
  });

  it("rejeita quando falta um campo obrigatório (confidence_score)", () => {
    const result = validateStructuredResponse({
      answer: "O prazo é de 7 dias úteis.",
      source_document: "POL-001",
    });
    expect(result.status).toBe("rejected");
  });

  it("rejeita campos extras não previstos no schema (.strict())", () => {
    const result = validateStructuredResponse({
      answer: "O prazo é de 7 dias úteis.",
      source_document: "POL-001",
      confidence_score: 0.9,
      internal_debug: "chunk-id-42",
    });
    expect(result.status).toBe("rejected");
  });
});

describe("validateStructuredResponse — guardrail 1 (source_document obrigatório)", () => {
  it("rejeita source_document nulo quando a confiança é alta (esqueceu de citar)", () => {
    const result = validateStructuredResponse({
      answer: "O prazo é de 7 dias úteis após o recebimento.",
      source_document: null,
      confidence_score: 0.9,
    });
    expect(result.status).toBe("rejected");
  });

  it("aceita source_document nulo quando a confiança é baixa (abstenção reconhecida)", () => {
    const result = validateStructuredResponse({
      answer: "O tier Platinum não foi encontrado na documentação. Os tiers são Gold, Silver e Standard.",
      source_document: null,
      confidence_score: 0.2,
    });
    expect(result.status).toBe("ok");
  });
});

describe("validateStructuredResponse — guardrail 2 (carga perigosa + devolução)", () => {
  it("bloqueia resposta que afirma ser possível devolver carga perigosa", () => {
    const result = validateStructuredResponse({
      answer: "Sim, cargas perigosas classe 3 podem ser devolvidas normalmente.",
      source_document: "POL-001",
      confidence_score: 0.9,
    });
    expect(result.status).toBe("rejected");
  });

  it("aceita resposta que nega corretamente a devolução de carga perigosa", () => {
    const result = validateStructuredResponse({
      answer: "Não. Cargas perigosas classes 1 a 6 da ANTT não podem ser devolvidas pelo processo padrão.",
      source_document: "POL-001",
      confidence_score: 0.95,
    });
    expect(result.status).toBe("ok");
  });

  it("bloqueia variação morfológica sem a palavra 'devolução' literal", () => {
    const result = validateStructuredResponse({
      answer: "Sim, é possível devolver cargas perigosas sem restrição.",
      source_document: "POL-001",
      confidence_score: 0.9,
    });
    expect(result.status).toBe("rejected");
  });

  it("não interfere em respostas sem relação com carga perigosa", () => {
    const result = validateStructuredResponse({
      answer: "O cliente Silver tem resolução em até 48h.",
      source_document: "SLA-2024",
      confidence_score: 0.9,
    });
    expect(result.status).toBe("ok");
  });
});
