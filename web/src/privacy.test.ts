import { describe, expect, it } from "vitest";
import { privacyNotice } from "./api";

const purpose = "acompanhar o desempenho do modelo";

describe("privacyNotice", () => {
  it("diz que o texto não é guardado quando a API não o guarda", () => {
    const text = privacyNotice({ stores_text: false, retention_days: 30, purpose });
    expect(text).toContain("não é guardado");
    expect(text).not.toContain("apagado");
  });

  it("diz o prazo quando a API guarda o texto", () => {
    const text = privacyNotice({ stores_text: true, retention_days: 7, purpose });
    expect(text).toContain("é guardado");
    expect(text).toContain("7 dias");
    expect(text).toContain("CPF");
  });

  it("não promete nada sem resposta da API", () => {
    expect(privacyNotice(null)).toContain("não foi possível confirmar");
  });
});
