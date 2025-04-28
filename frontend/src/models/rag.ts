export interface Query {
  text: string;
  conversation_id?: string;
  file?: File;
}

export interface RagQueryResponse {
  conversation: Conversation;
  answer: string;
}

export interface Message {
  type: 'human' | 'ai';
  content: string;
}

export interface Conversation {
  id: string;
  name: string;
  created_at: string;
  updated_at: string;
}

export interface ConversationDetail extends Conversation {
  messages: Message[];
}

export interface UpdateConversationPayload {
  name: string;
}
