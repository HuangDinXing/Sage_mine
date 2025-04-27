export interface Query {
  text: string;
  user_id: string;
  file?: File;
}

export interface RagQueryResponse {
  answer: string;
}
