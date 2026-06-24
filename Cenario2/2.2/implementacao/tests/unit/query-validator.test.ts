import { describe, it, expect } from "vitest";
import { validateQueryRequest } from "../../src/functions/query/validator";

describe("validateQueryRequest", () => {
  it("should accept a valid request with only question", () => {
    const result = validateQueryRequest({ question: "Qual o SLA do cliente Gold?" });
    expect(result.success).toBe(true);
    if (result.success) {
      expect(result.data.question).toBe("Qual o SLA do cliente Gold?");
    }
  });

  it("should accept a clientTier from the allowed enum", () => {
    const result = validateQueryRequest({ question: "x", clientTier: "Gold" });
    expect(result.success).toBe(true);
  });

  it("should reject a request missing question", () => {
    const result = validateQueryRequest({});
    expect(result.success).toBe(false);
    if (!result.success) {
      expect(result.error.details.some((d) => d.field === "question")).toBe(true);
    }
  });

  it("should reject an empty/whitespace question", () => {
    const result = validateQueryRequest({ question: "   " });
    expect(result.success).toBe(false);
  });

  it("should reject a non-string question", () => {
    const result = validateQueryRequest({ question: 42 });
    expect(result.success).toBe(false);
  });

  it("should reject a clientTier outside the enum", () => {
    const result = validateQueryRequest({ question: "x", clientTier: "Platinum" });
    expect(result.success).toBe(false);
    if (!result.success) {
      expect(result.error.details.some((d) => d.field === "clientTier")).toBe(true);
    }
  });
});
