import { assistantApi } from "./api";
import { AssistantMessage, Conversation } from "@/types/api";

const POLL_INTERVAL_MS = 2000;
const MAX_POLLS = 30; // 60 seconds max

/**
 * Send a message and poll until the assistant response is ready.
 * Returns the completed assistant message.
 *
 * NOTE: assistantApi.sendMessage now returns SendMessageResponse
 * (the actual backend shape), so we extract assistant_message here.
 */
export async function sendAndAwaitResponse(
  conversationId: number,
  content: string,
  onStatusUpdate?: (status: AssistantMessage["status"]) => void
): Promise<AssistantMessage> {
  const resp = await assistantApi.sendMessage(conversationId, content);
  const message = resp.assistant_message;

  // If already finished, return immediately
  if (message.status === "completed" || message.status === "failed") {
    onStatusUpdate?.(message.status);
    return message;
  }

  let polls = 0;
  while (polls < MAX_POLLS) {
    await new Promise((resolve) => setTimeout(resolve, POLL_INTERVAL_MS));
    polls++;

    const status = await assistantApi.getMessageStatus(conversationId, message.id);
    onStatusUpdate?.(status.assistant_message.status);

    if (status.assistant_message.status === "completed" || status.assistant_message.status === "failed") {
      return status.assistant_message;
    }
  }

  return { ...message, status: "failed" as const };
}

/**
 * Create a new conversation and return it.
 */
export async function startConversation(
  context: Record<string, unknown> = {}
): Promise<Conversation> {
  return assistantApi.createConversation(context);
}

/**
 * Get full conversation with messages.
 */
export async function loadConversation(id: number): Promise<Conversation> {
  return assistantApi.getConversation(id);
}
