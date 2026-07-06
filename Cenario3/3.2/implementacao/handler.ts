// src/functions/feedback/handler.ts
// Reescrita pós code-review do módulo gerado pelo Copilot (ver revisao-critica.md).
// Padrões (AGENTS.md / typescript-conventions): imports estáticos, Zod, pino,
// nunca logar dados pessoais (e-mail, nome).

import { app, type HttpRequest, type HttpResponseInit, type InvocationContext } from "@azure/functions";
import { CosmosClient } from "@azure/cosmos";
import { z } from "zod";
import { logger } from "../../shared/logger.js";

const feedbackRequestSchema = z
  .object({
    queryId: z.string().min(1, "queryId é obrigatório"),
    rating: z.number().int().min(1, "rating deve ser entre 1 e 5").max(5, "rating deve ser entre 1 e 5"),
    comment: z.string().trim().max(2000, "comment excede 2000 caracteres").optional(),
    attendantEmail: z.string().email("attendantEmail deve ser um e-mail válido"),
  })
  .strict();
type FeedbackRequest = z.infer<typeof feedbackRequestSchema>;

interface FeedbackRecord extends FeedbackRequest {
  timestamp: string;
}

function requireEnv(name: string): string {
  const value = process.env[name];
  if (!value) {
    throw new Error(`variável de ambiente obrigatória ausente: ${name}`);
  }
  return value;
}

// Import estático no topo (F3 da revisão): nunca `require` dinâmico dentro do handler.
const cosmosClient = new CosmosClient(requireEnv("COSMOS_CONNECTION_STRING"));
const feedbackContainer = cosmosClient.database("novatech").container("feedbacks");

function buildFeedbackRecord(input: FeedbackRequest): FeedbackRecord {
  return { ...input, timestamp: new Date().toISOString() };
}

export async function feedbackHandler(
  request: HttpRequest,
  context: InvocationContext,
): Promise<HttpResponseInit> {
  let body: unknown;
  try {
    body = await request.json();
  } catch (err) {
    logger.warn({ requestId: context.invocationId, err }, "corpo de feedback não é JSON válido");
    return { status: 400, jsonBody: { error: "Invalid request body" } };
  }

  const parsed = feedbackRequestSchema.safeParse(body);
  if (!parsed.success) {
    logger.warn(
      { requestId: context.invocationId, issues: parsed.error.issues },
      "feedback rejeitado na validação",
    );
    return {
      status: 400,
      jsonBody: {
        error: "Invalid request body",
        details: parsed.error.issues.map((issue) => ({
          field: issue.path.join(".") || "(root)",
          message: issue.message,
        })),
      },
    };
  }

  const feedback = buildFeedbackRecord(parsed.data);

  try {
    await feedbackContainer.items.create(feedback);
  } catch (err) {
    // Não logar `feedback` inteiro aqui: contém attendantEmail (dado pessoal).
    logger.error(
      { requestId: context.invocationId, queryId: feedback.queryId, err },
      "falha ao persistir feedback no Cosmos",
    );
    return { status: 502, jsonBody: { error: "Failed to store feedback" } };
  }

  // Log de sucesso: apenas campos não-pessoais (queryId, rating). attendantEmail
  // e comment (que pode conter texto livre identificável) nunca entram no log.
  logger.info(
    { requestId: context.invocationId, queryId: feedback.queryId, rating: feedback.rating },
    "feedback recebido",
  );

  return { status: 200, jsonBody: { status: "ok" } };
}

app.http("feedback", {
  methods: ["POST"],
  route: "feedback",
  authLevel: "function",
  handler: feedbackHandler,
});
