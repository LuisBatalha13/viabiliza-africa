import type { DisplayCurrency } from "@/lib/currency";

export type UserRole = "admin" | "financial" | "user" | "bank";

export type AdminDepartmentId =
  | "executive"
  | "partnerships"
  | "finance"
  | "hr"
  | "commercial"
  | "marketing"
  | "tech_ai"
  | "academia";

export interface AdminStaffAssignment {
  id?: string;
  user_id?: string;
  department: AdminDepartmentId;
  country_scope: string[];
  access_level: "viewer" | "operator" | "director";
  job_title?: string | null;
  is_active?: boolean;
  notes?: string | null;
  user?: {
    full_name: string;
    email: string;
    role: string;
    is_active: boolean;
  } | null;
}

export interface AdminScopeSummary {
  has_admin_access: boolean;
  is_super_admin: boolean;
  departments: AdminDepartmentId[];
  countries: string[];
  assignments: AdminStaffAssignment[];
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  preferred_currency?: DisplayCurrency;
  bank_code?: string | null;
  admin_scope?: AdminScopeSummary;
  created_at: string;
  updated_at: string;
}

export interface AuthResponse {
  user: User;
  access_token: string;
  refresh_token?: string;
  token_type: string;
  expires_in: number;
}

export interface ApiErrorShape {
  error?: {
    code?: string;
    message?: string;
    email?: string;
    details?: Record<string, string[]>;
  };
}

export interface RegistrationConfig {
  mode: "open" | "invite_only" | "admin_approval";
  terms_version: string;
  require_terms: boolean;
}
