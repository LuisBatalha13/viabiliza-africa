import assert from "node:assert/strict";
import test from "node:test";

import { buildQuickCreatePayload } from "../wizard/quick-payload.ts";
import { computeAnalysisDiff } from "../project-tabs/analysis-diff.ts";
import { getReportChapterOutline } from "../project-tabs/report-chapter-outline.ts";

test("buildQuickCreatePayload maps country currency, sanitizes investment and sets quick_mode", () => {
  const zaPayload = buildQuickCreatePayload({
    name: "Cape Solar Microgrid",
    country: "za",
    sector: "energy",
    investment_amount: "12.500.000",
    project_horizon_years: 10,
  });
  assert.equal(zaPayload.quick_mode, true);
  assert.equal(zaPayload.country, "ZA");
  assert.equal(zaPayload.currency, "ZAR");
  assert.equal(zaPayload.company_name, "Cape Solar Microgrid");
  assert.equal(zaPayload.investment_amount, "12500000");
  assert.equal(zaPayload.project_horizon_years, 10);

  const aoPayload = buildQuickCreatePayload({
    name: "AngoPay Fintech",
    company_name: "AngoPay, S.A.",
    country: "AO",
    currency: "USD",
    sector: "fintech",
    investment_amount: "1,250,000.50",
    project_horizon_years: 99,
  });
  assert.equal(aoPayload.currency, "USD");
  assert.equal(aoPayload.company_name, "AngoPay, S.A.");
  assert.equal(aoPayload.investment_amount, "1250000.50");
  assert.equal(aoPayload.project_horizon_years, 50);
});

test("computeAnalysisDiff computes directional KPI deltas and tracks changed assumptions", () => {
  const runV1 = {
    id: "run-1",
    created_at: "2026-12-06T10:00:00Z",
    indicators: {
      summary: {
        vpl: 10_000_000,
        vpl_equity: 8_000_000,
        tir: 22.0,
        payback_years: 4.5,
        dscr_min: 1.3,
        vuiff_score: 72.0,
        discount_rate: 14.0,
        cost_of_equity_ke_pct: 18.0,
        year1_cash_trough: -500_000,
      },
    },
    assumptions: {
      revenue_growth_rate: 8,
      opex_growth_rate: 5,
      tax_rate: 25,
      discount_rate: 14,
      tax_loss_carryforward_years: 5,
      year1_ramp_months: 0,
    },
  };

  const runV2 = {
    id: "run-2",
    created_at: "2026-12-06T11:00:00Z",
    indicators: {
      summary: {
        vpl: 15_000_000,
        vpl_equity: 12_000_000,
        tir: 26.5,
        payback_years: 3.6,
        dscr_min: 1.55,
        vuiff_score: 81.5,
        discount_rate: 12.0,
        cost_of_equity_ke_pct: 17.0,
        year1_cash_trough: 250_000,
      },
    },
    assumptions: {
      revenue_growth_rate: 12,
      opex_growth_rate: 5,
      tax_rate: 25,
      discount_rate: 12,
      tax_loss_carryforward_years: 5,
      year1_ramp_months: 4,
    },
  };

  const diff = computeAnalysisDiff(runV1, runV2);
  assert.equal(diff.changedAssumptionsCount, 3);

  const byKey = Object.fromEntries(diff.metrics.map((m) => [m.key, m]));
  assert.equal(byKey.vpl.delta, 5_000_000);
  assert.equal(byKey.vpl.deltaPct, 50);
  assert.equal(byKey.vpl.improved, true);

  // Lower payback and lower discount rate should register as improvements
  assert.equal(Number(byKey.payback_years.delta?.toFixed(2)), -0.9);
  assert.equal(byKey.payback_years.improved, true);
  assert.equal(byKey.discount_rate.improved, true);
  assert.equal(byKey.vuiff_score.delta, 9.5);
});

test("getReportChapterOutline returns institutional outlines for international, banks and 2-page teaser", () => {
  const fintechVuiff = getReportChapterOutline("international", "feasibility_study", "pt", "fintech");
  assert.match(fintechVuiff.complianceTag, /4\/25/);
  assert.equal(fintechVuiff.chapters.length, 5);

  const teaser = getReportChapterOutline("international", "executive_summary_2p", "en");
  assert.equal(teaser.estimatedPages, "2");
  assert.equal(teaser.chapters.length, 2);

  const bfa = getReportChapterOutline("bfa", "bank_financing", "pt", "fintech");
  assert.match(bfa.complianceTag, /Aviso 4\/25/);
  assert.ok(bfa.chapters.some((c) => c.title.includes("3.1.B")));

  const bda = getReportChapterOutline("bda", "feasibility_study", "pt");
  assert.match(bda.complianceTag, /Modelo 501/);

  const fada = getReportChapterOutline("fada", "feasibility_study", "pt");
  assert.equal(fada.estimatedPages, "11");
});
