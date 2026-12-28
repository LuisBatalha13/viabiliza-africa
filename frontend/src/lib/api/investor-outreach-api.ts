import { apiBlob, apiRequest, buildQuery } from "@/lib/api/http-client";

export type InvestorCategory =
  | "institutional_bank"
  | "institutional_fund_dfi"
  | "institutional_corporate"
  | "individual_accredited_national"
  | "individual_international_diaspora";

export type InvestorInstrument = "debt" | "equity" | "mezzanine" | "leasing" | "co_investment";

export interface InvestorProfile {
  id?: string;
  user_id?: string;
  investor_category: InvestorCategory;
  entity_name: string;
  country_code: string;
  is_international: boolean;
  kyc_status: "pending" | "verified" | "rejected";
  tax_or_reg_id?: string | null;
  min_ticket_usd: number;
  max_ticket_usd: number;
  preferred_sectors: string[];
  preferred_instruments: InvestorInstrument[];
  accredited_declared: boolean;
}

export interface DealRoomListing {
  id: string;
  project_id: string | null;
  anonymized_title: string;
  sector: string;
  country_code: string;
  currency: string;
  target_funding_amount: number;
  min_investor_ticket: number;
  instrument_types: InvestorInstrument[];
  vdi_decision: string;
  viri_score: number | null;
  bankability_score: number | null;
  expected_irr_pct: number | null;
  national_talent_target_pct: number;
  teaser_summary: string | null;
  nda_signed: boolean;
  investcontrol_unlocked: boolean;
  my_interest?: {
    id: string;
    status: string;
    commitment_amount: number;
    currency: string;
    instrument_type: string;
    investcontrol_granted: boolean;
  } | null;
}

export interface MyInvestmentItem {
  id: string;
  listing_id: string;
  project_id: string;
  instrument_type: string;
  commitment_amount: number;
  currency: string;
  status: string;
  investcontrol_granted: boolean;
  investcontrol_granted_at?: string | null;
  project_deal_room_listings?: {
    anonymized_title?: string;
    sector?: string;
    country_code?: string;
    national_talent_target_pct?: number;
    vdi_decision?: string;
  } | null;
}

export const investorApi = {
  getProfile: () =>
    apiRequest<{ profile: InvestorProfile | null; migration_required?: boolean }>("/investor/profile", "GET"),

  upsertProfile: (payload: Partial<InvestorProfile>) =>
    apiRequest<{ profile: InvestorProfile }>("/investor/profile", "POST", payload),

  listDealRoom: (params?: { country?: string; sector?: string }) =>
    apiRequest<{ items: DealRoomListing[]; total: number; migration_required?: boolean }>(
      `/investor/deal-room${buildQuery({ country: params?.country, sector: params?.sector })}`,
      "GET",
    ),

  signNda: (listingId: string) =>
    apiRequest<{ project_id: string; nda_signed: boolean }>(`/investor/deal-room/${listingId}/nda`, "POST", {}),

  publishProject: (
    projectId: string,
    payload?: {
      anonymized_title?: string;
      target_funding_amount?: number;
      national_talent_target_pct?: number;
      vdi_decision?: string;
      teaser_summary?: string;
    },
  ) =>
    apiRequest<{ listing: DealRoomListing }>(`/investor/deal-room/publish/${projectId}`, "POST", payload || {}),

  fundProject: (
    listingId: string,
    payload: {
      instrument_type: InvestorInstrument;
      commitment_amount: number;
      currency?: string;
      notes?: string;
    }
  ) =>
    apiRequest<{
      project_id: string;
      investcontrol_unlocked: boolean;
      investcontrol_activated: boolean;
      investcontrol_url: string;
    }>(`/investor/deal-room/${listingId}/fund`, "POST", payload),

  listMyInvestments: () =>
    apiRequest<{ items: MyInvestmentItem[]; total: number; migration_required?: boolean }>(
      "/investor/my-investments",
      "GET",
    ),
};

export const partnershipOutreachApi = {
  downloadOficioPdf: async (partnershipId: string, payload?: { template_id?: string; custom_note?: string }) => {
    const qs = buildQuery({
      template_id: payload?.template_id,
      custom_note: payload?.custom_note,
    });
    const { blob, filename } = await apiBlob(`/admin/command/partnerships/${partnershipId}/oficio-pdf${qs}`);
    const finalName = filename || `Oficio_Viabiliza_${partnershipId.slice(0, 8)}.pdf`;
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = finalName;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    return finalName;
  },

  sendOutreachEmail: (
    partnershipId: string,
    payload?: { recipient_email?: string; template_id?: string; custom_note?: string }
  ) =>
    apiRequest<{
      sent: boolean;
      status: string;
      recipient_email: string;
      document_ref_code: string;
      template_id: string;
      filename: string;
    }>(`/admin/command/partnerships/${partnershipId}/send-outreach`, "POST", payload || {}),
};
