// Formatos do tradutor: os do contrato (`contract.ts`), com a decisão do modelo de ML por palavra.
import type { PrivacyInfo, TranslateResponse } from "./contract";

export type { Decision, PrivacyInfo, MatchKind, TranslateResponse, WordMatch } from "./contract";

export interface Phrase {
  text: string;
  glosses: string[];
  ignored: string[];
}

export interface Category {
  id: string;
  label: string;
  phrases: Phrase[];
}

export interface SignInfo {
  gloss: string;
  forms: string[];
  contexts: string[];
  note: string | null;
}

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export async function translate(text: string): Promise<TranslateResponse> {
  const response = await fetch(`${API_URL}/translate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  if (!response.ok) {
    throw new Error(await errorMessage(response));
  }
  return response.json();
}

export async function fetchCategories(): Promise<Category[]> {
  const response = await fetch(`${API_URL}/categories`);
  if (!response.ok) {
    throw new Error(`A API respondeu ${response.status}`);
  }
  return (await response.json()).categories;
}

export async function fetchVocabulary(): Promise<SignInfo[]> {
  const response = await fetch(`${API_URL}/vocabulary`);
  if (!response.ok) {
    throw new Error(`A API respondeu ${response.status}`);
  }
  return (await response.json()).signs;
}

export async function fetchPrivacy(): Promise<PrivacyInfo> {
  const response = await fetch(`${API_URL}/privacy`);
  if (!response.ok) {
    throw new Error(`A API respondeu ${response.status}`);
  }
  return response.json();
}

// Aviso de privacidade do tradutor, conforme o que a API diz que guarda. Sem resposta da API, o aviso
// não promete nada e só pede para não digitar dado pessoal.
export function privacyNotice(info: PrivacyInfo | null): string {
  const advice = "Não digite nome, CPF, endereço ou dados de saúde de alguém.";
  if (info === null) {
    return `Privacidade: não foi possível confirmar o que a API guarda. ${advice}`;
  }
  if (!info.stores_text) {
    return `Privacidade: o texto que você digita não é guardado. Para ${info.purpose}, guardamos só números (decisão do modelo para cada palavra, probabilidade e tempo de resposta).`;
  }
  return `Privacidade: o texto que você digita é guardado para ${info.purpose} e apagado depois de ${info.retention_days} dias. ${advice}`;
}

// A API devolve `detail` como texto nos erros que ela mesma gera (ex.: 422 sem sinais).
async function errorMessage(response: Response): Promise<string> {
  try {
    const body = await response.json();
    if (typeof body.detail === "string") {
      return body.detail;
    }
  } catch {
    // corpo sem JSON: cai na mensagem genérica
  }
  return `A API respondeu ${response.status}`;
}
