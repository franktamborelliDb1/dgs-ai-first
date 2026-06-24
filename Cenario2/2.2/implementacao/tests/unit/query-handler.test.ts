import { describe, it, expect } from "vitest";
import type { HttpRequest, InvocationContext } from "@azure/functions";
import { queryHandler } from "../../src/functions/query/handler";

/** Stub mínimo de HttpRequest: o handler só usa request.json(). */
function makeRequest(jsonImpl: () => Promise<unknown>): HttpRequest {
  return { json: jsonImpl } as unknown as HttpRequest;
}
const ctx = {} as InvocationContext;

describe("queryHandler", () => {
  it("should return 200 for a valid POST body", async () => {
    const res = await queryHandler(
      makeRequest(async () => ({ question: "Qual o SLA do cliente Gold?" })),
      ctx,
    );
    expect(res.status).toBe(200);
  });

  it("should return 400 with field details when question is missing", async () => {
    const res = await queryHandler(makeRequest(async () => ({})), ctx);
    expect(res.status).toBe(400);
    const body = res.jsonBody as { details: { field: string }[] };
    expect(body.details.some((d) => d.field === "question")).toBe(true);
  });

  it("should return 400 when the body is not valid JSON", async () => {
    const res = await queryHandler(
      makeRequest(async () => {
        throw new SyntaxError("invalid json");
      }),
      ctx,
    );
    expect(res.status).toBe(400);
  });
});
