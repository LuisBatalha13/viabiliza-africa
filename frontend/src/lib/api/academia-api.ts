import { apiBlob, apiRequest } from "@/lib/api/http-client";
import type { AcademiaManualResponse } from "@/lib/types/academia";

export const academiaApi = {
  getManual(language: "pt" | "en" | "fr" = "pt") {
    return apiRequest<AcademiaManualResponse>(`/academia/manual?language=${language}`, "GET");
  },
  exportManual(
    format: "pdf" | "docx",
    language: "pt" | "en" | "fr" = "pt",
    chapter?: string,
  ) {
    const qs = new URLSearchParams({ format, language });
    if (chapter) qs.set("chapter", chapter);
    return apiBlob(`/academia/export?${qs.toString()}`);
  },
};
