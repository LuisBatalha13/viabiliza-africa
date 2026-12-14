export type ReportType =
  | "international"
  | "academic"
  | "world_bank"
  | "ifc"
  | "afdb"
  | "adb"
  | "unido"
  | "mit"
  | "bfa"
  | "bda"
  | "fada";
export type ReportLanguage = "pt" | "en" | "fr";
export type ReportTemplateStyle =
  | "classic"
  | "modern"
  | "minimal"
  | "executive"
  | "corporate";

export type ReportCoverModelId =
  | "sector_flag_white"
  | "navy_duotone_editorial"
  | "geometric_diagonal"
  | "candlestick_flag_premium"
  | "sovereign_heritage_premium"
  | "sovereign_map_executive_premium";

export interface ReportCoverModelOption {
  id: ReportCoverModelId;
  tier: "standard" | "premium";
  label_pt: string;
  label_en: string;
  label_fr?: string;
  description_pt: string;
  description_en: string;
  description_fr?: string;
  preview: {
    bg: string;
    primary: string;
    accent: string;
    layout: string;
  };
}

export interface ReportDividerPresetOption {
  id: string;
  tier: "standard" | "premium";
  filename: string;
  source_dir: string;
  recommended_parts: Array<"I" | "II" | "III" | "IV">;
  label_pt: string;
  label_en: string;
  label_fr?: string;
  dark_bg: string | null;
}

export interface ReportTemplateOption {
  id: ReportTemplateStyle;
  label_pt: string;
  label_en: string;
  description_pt: string;
  description_en: string;
  colors: {
    primary: string;
    secondary: string;
    accent: string;
    surface: string;
    cover_layout: string;
  };
}

export interface Report {
  id: string;
  project_id: string;
  report_type: string;
  report_type_label: string;
  language: string;
  currency: string;
  title?: string;
  status: string;
  verification_hash?: string | null;
  hash?: string | null;
  qr_code_data?: string | null;
  qr_code_url?: string | null;
  file_size_bytes: number | null;
  metadata?: {
    template_style?: ReportTemplateStyle;
    template_label?: string;
    [key: string]: unknown;
  };
  created_at: string;
}

export interface ReportsListResponse {
  items: Report[];
  total: number;
}

export interface SendReportEmailResult {
  message: string;
  to: string;
  subject?: string;
  sent_at?: string;
  verification_hash?: string;
}
