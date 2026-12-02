export interface OfficeCapability {
  key: string;
  label_pt: string;
}

export interface OfficeClientProjectSummary {
  id: string;
  name: string;
  status: string;
  sector: string;
  currency: string;
  investment_amount: string;
}

export interface OfficeClientCompany {
  id: string;
  owner_id: string;
  company_name: string;
  company_tax_id: string | null;
  promoter_type: string;
  sector: string | null;
  country: string;
  currency: string;
  company_province: string | null;
  company_municipality: string | null;
  company_address: string | null;
  company_activity: string | null;
  company_phone: string | null;
  company_email: string | null;
  company_website: string | null;
  rep_full_name: string | null;
  rep_email: string | null;
  rep_id_number: string | null;
  rep_phone: string | null;
  rep_role: string | null;
  notes: string | null;
  status: string;
  projects_count: number;
  total_investment: number;
  investment_currency: string;
  projects: OfficeClientProjectSummary[];
  created_at: string;
  updated_at: string;
}

export interface OfficeProjectRow {
  id: string;
  name: string;
  company_name: string;
  company_tax_id?: string | null;
  client_company_id?: string | null;
  client_company_name?: string;
  sector?: string;
  sector_label?: string;
  country?: string;
  currency?: string;
  investment_amount?: string;
  promoter_type?: string;
  status: string;
  status_label?: string;
  shares_count: number;
  updated_at?: string;
}

export interface OfficeDashboard {
  owner: { id: string; full_name: string; email: string };
  stats: {
    clients_count?: number;
    unlinked_companies_count?: number;
    projects_count: number;
    active_projects_count?: number;
    members_count: number;
    shared_slots: number;
  };
  capability_catalog: OfficeCapability[];
  client_companies?: OfficeClientCompany[];
  projects: OfficeProjectRow[];
}

export interface OfficeMember {
  id: string;
  owner_id: string;
  user_id: string | null;
  email: string;
  full_name: string;
  job_title: string;
  status: string;
  notes: string | null;
  project_ids: string[];
  created_at: string;
  updated_at: string;
}

export interface AdminOfficeSummary {
  owner_id: string;
  owner_name: string;
  owner_email: string;
  active_members: number;
  projects_count: number;
}
