// HTTP trigger do query endpoint (Azure Functions v4).
// QE-01: setup do endpoint + validação de input. O fluxo de RAG entra na QE-06.
// Padrões (ver plan.md / AGENTS.md): Azure Functions v4, Zod, sem console.log.

import {
  app,
  type HttpRequest,
  type HttpResponseInit,
  type InvocationContext,
} from "@azure/functions";
import { validateQueryRequest } from "./validator";

export async function queryHandler(
  request: HttpRequest,
  _context: InvocationContext,
): Promise<HttpResponseInit> {
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return {
      status: 400,
      jsonBody: {
        error: "Invalid request body",
        details: [{ field: "(root)", message: "corpo não é JSON válido" }],
      },
    };
  }

  const result = validateQueryRequest(body);
  if (!result.success) {
    return { status: 400, jsonBody: result.error };
  }

  // TODO (QE-06): search → prompt-builder → completion → response-builder
  // (resposta final com source_document e confidence).
  return { status: 200, jsonBody: { status: "ok" } };
}

app.http("query", {
  methods: ["POST"],
  route: "query",
  authLevel: "function",
  handler: queryHandler,
});
