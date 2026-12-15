import type { BillingPeriod, PricingPromotion, SubscriptionPlan } from "@/lib/types/subscription";
import type { AppLocale } from "@/i18n";

export function periodAoaKey(period: BillingPeriod): keyof SubscriptionPlan {
  switch (period) {
    case "pass_24h":
      return "price_pass_24h_aoa" as keyof SubscriptionPlan;
    case "pass_48h":
      return "price_pass_48h_aoa" as keyof SubscriptionPlan;
    case "pass_72h":
      return "price_pass_72h_aoa" as keyof SubscriptionPlan;
    case "pass_7d":
      return "price_pass_7d_aoa" as keyof SubscriptionPlan;
    case "monthly":
      return "price_monthly_aoa";
    case "semiannual":
      return "price_semiannual_aoa";
    default:
      return "price_yearly_aoa";
  }
}

export function referenceAoaKey(period: BillingPeriod): string {
  switch (period) {
    case "pass_24h":
      return "reference_pass_24h_aoa";
    case "pass_48h":
      return "reference_pass_48h_aoa";
    case "pass_72h":
      return "reference_pass_72h_aoa";
    case "pass_7d":
      return "reference_pass_7d_aoa";
    case "monthly":
      return "reference_monthly_aoa";
    case "semiannual":
      return "reference_semiannual_aoa";
    default:
      return "reference_yearly_aoa";
  }
}

export function periodSuffix(period: BillingPeriod, locale: AppLocale | string = "pt"): string {
  if (locale === "en") {
    switch (period) {
      case "pass_24h":
        return "/ 24h";
      case "pass_48h":
        return "/ 48h";
      case "pass_72h":
        return "/ 72h";
      case "pass_7d":
        return "/ 7 days";
      case "monthly":
        return "/ month";
      case "semiannual":
        return "/ 6 months";
      default:
        return "/ year";
    }
  }
  if (locale === "fr") {
    switch (period) {
      case "pass_24h":
        return "/ 24h";
      case "pass_48h":
        return "/ 48h";
      case "pass_72h":
        return "/ 72h";
      case "pass_7d":
        return "/ 7 jours";
      case "monthly":
        return "/ mois";
      case "semiannual":
        return "/ 6 mois";
      default:
        return "/ an";
    }
  }
  switch (period) {
    case "pass_24h":
      return " Kz / 24h";
    case "pass_48h":
      return " Kz / 48h";
    case "pass_72h":
      return " Kz / 72h";
    case "pass_7d":
      return " Kz / 7 dias";
    case "monthly":
      return " Kz/mês";
    case "semiannual":
      return " Kz/semestre";
    default:
      return " Kz/ano";
  }
}

export function periodLabel(period: BillingPeriod, locale: AppLocale | string = "pt"): string {
  if (locale === "en") {
    switch (period) {
      case "pass_24h":
        return "24-Hour Pass";
      case "pass_48h":
        return "48-Hour Pass";
      case "pass_72h":
        return "72-Hour Pass";
      case "pass_7d":
        return "7-Day Pass";
      case "monthly":
        return "Monthly";
      case "semiannual":
        return "Semiannual";
      default:
        return "Annual";
    }
  }
  if (locale === "fr") {
    switch (period) {
      case "pass_24h":
        return "Pass 24h";
      case "pass_48h":
        return "Pass 48h";
      case "pass_72h":
        return "Pass 72h";
      case "pass_7d":
        return "Pass 7 jours";
      case "monthly":
        return "Mensuel";
      case "semiannual":
        return "Semestriel";
      default:
        return "Annuel";
    }
  }
  switch (period) {
    case "pass_24h":
      return "Passe 24 Horas";
    case "pass_48h":
      return "Passe 48 Horas";
    case "pass_72h":
      return "Passe 72 Horas";
    case "pass_7d":
      return "Passe 7 Dias";
    case "monthly":
      return "Mensal";
    case "semiannual":
      return "Semestral";
    default:
      return "Anual";
  }
}

function coerceAoa(value: unknown): number | null {
  if (typeof value === "number" && Number.isFinite(value)) return value;
  if (typeof value === "string" && value.trim()) {
    const normalized = value.replace(/\s/g, "").replace(",", ".");
    const n = Number(normalized);
    return Number.isFinite(n) ? n : null;
  }
  return null;
}

export function getFixedAoa(plan: SubscriptionPlan, period: BillingPeriod): number | null {
  const key = periodAoaKey(period);
  const fromPlan = coerceAoa(plan[key]);
  if (fromPlan != null) return fromPlan;
  const fromFeatures = coerceAoa(plan.features?.[key as keyof typeof plan.features]);
  if (fromFeatures != null) return fromFeatures;
  const preview = plan.pricing_preview?.[period];
  return coerceAoa(preview?.price_fixed_aoa);
}

export function getReferenceAoa(plan: SubscriptionPlan, period: BillingPeriod): number | null {
  const key = referenceAoaKey(period) as keyof SubscriptionPlan;
  const fromPlan = coerceAoa(plan[key]);
  if (fromPlan != null) return fromPlan;
  const fromFeatures = coerceAoa(plan.features?.[key as keyof typeof plan.features]);
  if (fromFeatures != null) return fromFeatures;
  const preview = plan.pricing_preview?.[period];
  return coerceAoa(preview?.price_reference_aoa);
}

export function promotionalAoa(reference: number, discountPct = 20): number {
  return Math.round(reference * (1 - discountPct / 100));
}

export function resolveDisplayAoa(
  plan: SubscriptionPlan,
  period: BillingPeriod,
  promotion?: PricingPromotion | null,
): { pay: number; reference: number | null; promoActive: boolean } {
  const fixed = getFixedAoa(plan, period);
  const reference = getReferenceAoa(plan, period);
  const preview = plan.pricing_preview?.[period];
  const promoActive = Boolean(promotion?.active ?? preview?.promotion_applied);

  if (promoActive && preview?.subtotal != null) {
    const pay = coerceAoa(preview.subtotal);
    if (pay != null) {
      return { pay, reference: reference ?? coerceAoa(preview.price_reference_aoa), promoActive: true };
    }
  }

  if (fixed == null) return { pay: 0, reference, promoActive: false };

  if (promoActive && reference != null) {
    return { pay: promotionalAoa(reference, promotion?.discount_pct ?? 20), reference, promoActive: true };
  }
  return { pay: fixed, reference: promoActive ? reference : null, promoActive };
}

export function formatAoa(amount: number): string {
  return amount.toLocaleString("pt-AO", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}
