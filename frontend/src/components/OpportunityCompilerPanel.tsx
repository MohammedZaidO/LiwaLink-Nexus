"use client";

import React, { useEffect, useState } from "react";
import {
  ShieldCheck,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  Layers,
  Zap,
  RefreshCw,
} from "lucide-react";
import { api } from "@/lib/api";
import { useLang } from "@/lib/i18n";

type PresetId = "strict200" | "uplift350" | "bom180" | "stress900";

interface PresetConfig {
  id: PresetId;
  labelEn: string;
  labelAr: string;
  items: { product_id: string; quantity: number }[];
  deadline: number;
  budget: number;
}

const PRESETS: PresetConfig[] = [
  {
    id: "strict200",
    labelEn: "200 Boxes • Strict AED 8,500",
    labelAr: "200 صندوق • ميزانية صارمة 8,500 د.إ",
    items: [{ product_id: "prod-sku-date-box", quantity: 200 }],
    deadline: 5,
    budget: 8500,
  },
  {
    id: "uplift350",
    labelEn: "350 Boxes • Cooperative Uplift",
    labelAr: "350 صندوق • رفع القدرة التعاونية",
    items: [{ product_id: "prod-sku-date-box", quantity: 350 }],
    deadline: 5,
    budget: 18000,
  },
  {
    id: "bom180",
    labelEn: "180 Multi-BOM Gift Hamper",
    labelAr: "180 سلة هدايا متعددة المكونات",
    items: [
      { product_id: "prod-sku-date-box", quantity: 100 },
      { product_id: "prod-sku-sidr-honey", quantity: 40 },
      { product_id: "prod-sku-gahwa", quantity: 40 },
    ],
    deadline: 5,
    budget: 14000,
  },
  {
    id: "stress900",
    labelEn: "900 Boxes • Capacity Stress",
    labelAr: "900 صندوق • اختبار ضغط السعة",
    items: [{ product_id: "prod-sku-date-box", quantity: 900 }],
    deadline: 5,
    budget: 60000,
  },
];

export function OpportunityCompilerPanel() {
  const { lang } = useLang();
  const isAr = lang === "ar";

  const [presetId, setPresetId] = useState<PresetId>("bom180");
  const [items, setItems] = useState<{ product_id: string; quantity: number }[]>(PRESETS[2].items);
  const [deadline, setDeadline] = useState<number>(PRESETS[2].deadline);
  const [budget, setBudget] = useState<number>(PRESETS[2].budget);
  const [hardBudget, setHardBudget] = useState<boolean>(true);
  const [smallOnly, setSmallOnly] = useState<boolean>(false);
  const [excludedIds, setExcludedIds] = useState<string[]>([]);
  const [selectedPlanMode, setSelectedPlanMode] = useState<"primary" | "cost_minimized" | "balanced" | "max_participation">("primary");

  const [result, setResult] = useState<any | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [humanAccepted, setHumanAccepted] = useState(false);
  const [decisionStatus, setDecisionStatus] = useState<"pending" | "approved" | "rejected">("pending");

  async function runCompile(override?: {
    items?: { product_id: string; quantity: number }[];
    deadline?: number;
    budget?: number;
    hardBudget?: boolean;
    smallOnly?: boolean;
    excludedIds?: string[];
  }) {
    setBusy(true);
    setError(null);
    setHumanAccepted(false);
    setDecisionStatus("pending");
    try {
      const payload = {
        items: override?.items ?? items,
        deadline_days: override?.deadline ?? deadline,
        budget_aed: override?.budget ?? budget,
        enforce_hard_budget: override?.hardBudget ?? hardBudget,
        require_small_producer: override?.smallOnly ?? smallOnly,
        excluded_producer_ids: override?.excludedIds ?? excludedIds,
      };
      const res = await api.compileOpportunity(payload);
      setResult(res);
      setSelectedPlanMode("primary");
    } catch (e: any) {
      setError(e?.message || "Compilation failed");
    } finally {
      setBusy(false);
    }
  }

  useEffect(() => {
    runCompile();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function applyPreset(p: PresetConfig) {
    setPresetId(p.id);
    setItems(p.items);
    setDeadline(p.deadline);
    setBudget(p.budget);
    setExcludedIds([]);
    runCompile({ items: p.items, deadline: p.deadline, budget: p.budget, excludedIds: [] });
  }

  function toggleDisruptedProducer(pid: string) {
    const next = excludedIds.includes(pid)
      ? excludedIds.filter((x) => x !== pid)
      : [...excludedIds, pid];
    setExcludedIds(next);
    runCompile({ excludedIds: next });
  }

  const displayedPlan =
    !result
      ? null
      : selectedPlanMode === "primary"
      ? result.primary_plan
      : result.alternative_plans?.[selectedPlanMode] || result.primary_plan;

  const cert = result?.cooperative_resilience_certificate;
  const val = result?.independent_validation;
  const uplift = result?.cooperative_opportunity_uplift;
  const feas = result?.feasibility_assessment;
  const isAlternativeView = selectedPlanMode !== "primary";
  const displayedFullyFeasible =
    Boolean(displayedPlan && feas && displayedPlan.fulfilled_units >= feas.requested_units && feas.requested_units > 0);
  const displayedClassification =
    !displayedPlan || !feas
      ? ""
      : displayedPlan.fulfilled_units === 0
      ? "infeasible_zero_allocation"
      : displayedPlan.fulfilled_units >= feas.requested_units
      ? "full_fulfilment"
      : "partial_feasible_allocation";

  return (
    <div className="space-y-6">
      {/* Step 1: Select or Customize Commercial Procurement Opportunity */}
      <div className="rounded-2xl bg-charcoal-900 border border-charcoal-800 p-4 sm:p-5 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h2 className="font-display text-lg font-semibold text-white flex items-center gap-2">
              <Layers className="w-4 h-4 text-bronze-400 shrink-0" />
              {isAr
                ? "مُترجم الفرص الاقتصادية الإقليمية وتقييم المرونة التعاونية"
                : "Regional Economic Opportunity Compiler & Cooperative Resilience Assessment"}
            </h2>
            <p className="text-xs text-charcoal-300 mt-0.5">
              {isAr
                ? "بيانات مرجعية • تحسين COIN-OR CBC • مقارنة الجدوى الفردية مقابل التعاونية، التحقق المستقل من القيود، اختبار ضغط شبكة الموردين N-1، واعتماد بشري إلزامي."
                : "Reference Dataset • COIN-OR CBC MILP • Compare individual vs. cooperative feasibility, inspect independent constraint validation, run N-1 supply network stress tests, and require human approval."}
            </p>
          </div>
          <button
            type="button"
            onClick={() => runCompile()}
            disabled={busy}
            className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-xl bg-bronze-500 hover:bg-bronze-400 text-charcoal-950 font-semibold text-xs transition-colors disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${busy ? "animate-spin" : ""}`} />
            {busy
              ? isAr
                ? "جاري التحسين..."
                : "Compiling MILP..."
              : isAr
              ? "تشغيل المُترجم الرياضي"
              : "Compile Opportunity"}
          </button>
        </div>

        {/* Presets */}
        <div className="flex flex-wrap gap-2">
          {PRESETS.map((p) => (
            <button
              key={p.id}
              type="button"
              onClick={() => applyPreset(p)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
                presetId === p.id
                  ? "bg-bronze-500/20 border-bronze-400 text-bronze-200"
                  : "bg-charcoal-950 border-charcoal-700 text-charcoal-300 hover:text-white"
              }`}
            >
              {isAr ? p.labelAr : p.labelEn}
            </button>
          ))}
        </div>

        {/* Editable Parameters */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 pt-1">
          <label className="block text-xs text-charcoal-300">
            <span>{isAr ? "الكمية (أول منتج)" : "Primary SKU Quantity"}</span>
            <input
              type="number"
              min={1}
              max={2000}
              aria-label="Primary SKU Quantity"
              value={items[0]?.quantity ?? 200}
              onChange={(e) => {
                const q = Math.max(1, Number(e.target.value) || 1);
                setItems([{ ...items[0], quantity: q }, ...items.slice(1)]);
              }}
              className="mt-1 w-full rounded-lg bg-charcoal-950 border border-charcoal-700 px-3 py-2 text-sm text-white"
            />
          </label>
          <label className="block text-xs text-charcoal-300">
            <span>{isAr ? "الموعد النهائي (أيام)" : "Delivery Deadline (days)"}</span>
            <input
              type="number"
              min={1}
              max={30}
              aria-label="Delivery Deadline Days"
              value={deadline}
              onChange={(e) => setDeadline(Math.max(1, Math.min(30, Number(e.target.value) || 1)))}
              className="mt-1 w-full rounded-lg bg-charcoal-950 border border-charcoal-700 px-3 py-2 text-sm text-white"
            />
          </label>
          <label className="block text-xs text-charcoal-300">
            <span>{isAr ? "الميزانية القصوى (د.إ)" : "Budget Cap (AED)"}</span>
            <input
              type="number"
              min={100}
              step={100}
              aria-label="Budget Cap AED"
              value={budget}
              onChange={(e) => setBudget(Math.max(100, Number(e.target.value) || 100))}
              className="mt-1 w-full rounded-lg bg-charcoal-950 border border-charcoal-700 px-3 py-2 text-sm text-white"
            />
          </label>
          <div className="flex flex-col justify-center gap-2 pt-2 text-xs text-charcoal-200">
            <label className="inline-flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={hardBudget}
                onChange={(e) => setHardBudget(e.target.checked)}
                className="rounded border-charcoal-600"
              />
              {isAr ? "فرض سقف الميزانية الصارم" : "Enforce Hard Budget Cap"}
            </label>
            <label className="inline-flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={smallOnly}
                onChange={(e) => setSmallOnly(e.target.checked)}
                className="rounded border-charcoal-600"
              />
              {isAr ? "المنتجون الصغار والأسر المنتجة فقط" : "Small / Family Producers Only"}
            </label>
          </div>
        </div>

        {error && (
          <div className="rounded-lg bg-red-500/15 border border-red-500/40 px-3 py-2 text-xs text-red-200">
            {error}
          </div>
        )}
      </div>

      {result && displayedPlan && cert && val && uplift && feas && (
        <>
          {/* Step 2 & 3: Cooperative Opportunity Uplift + Independent Validation KPIs */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <div className="rounded-xl bg-charcoal-900 border border-charcoal-800 p-4">
              <div className="text-[11px] uppercase tracking-wider text-charcoal-400">
                {isAr ? "رفع القدرة التعاونية" : "Cooperative Opportunity Uplift"}
              </div>
              <div className="mt-1 text-2xl font-display font-bold text-emerald-400">
                +{uplift.uplift_units}{" "}
                <span className="text-xs font-mono text-emerald-300">
                  {uplift.relative_uplift_pct != null ? `(+${uplift.relative_uplift_pct}%)` : ""}
                </span>
              </div>
              <div className="text-xs text-charcoal-300 mt-1">
                {isAr
                  ? `تعاوني ${uplift.max_feasible_cooperative_units} مقابل فردي ${uplift.max_feasible_single_producer_units}`
                  : `Coop ${uplift.max_feasible_cooperative_units} vs Single ${uplift.max_feasible_single_producer_units} units`}
              </div>
            </div>

            <div className="rounded-xl bg-charcoal-900 border border-charcoal-800 p-4">
              <div className="text-[11px] uppercase tracking-wider text-charcoal-400">
                {isAr ? "حالة التلبية والتكلفة" : "Fulfilment & Total Cost"}
              </div>
              <div className="mt-1 text-2xl font-display font-bold text-white">
                {displayedPlan.fulfilled_units}/{feas.requested_units}
              </div>
              <div className="text-xs text-charcoal-300 mt-1">
                AED {Number(displayedPlan.total_cost_aed).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })} •{" "}
                <span className={displayedFullyFeasible ? "text-emerald-400" : "text-amber-300"}>
                  {displayedClassification}
                </span>
              </div>
            </div>

            <div className="rounded-xl bg-charcoal-900 border border-charcoal-800 p-4">
              <div className="text-[11px] uppercase tracking-wider text-charcoal-400">
                {isAr
                  ? isAlternativeView
                    ? "فحص الخطة البديلة (الأساسية موثقة)"
                    : "التحقق المستقل من القيود"
                  : isAlternativeView
                  ? "Alternative Plan Check (Primary Validated)"
                  : "Independent Validator"}
              </div>
              <div className="mt-1 flex items-center gap-1.5 text-lg font-semibold">
                {isAlternativeView ? (
                  displayedPlan.constraint_violations === 0 ? (
                    <>
                      <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
                      <span className="text-emerald-300">
                        {isAr ? "0 مخالفات (بديل)" : "0 solver violations (alt)"}
                      </span>
                    </>
                  ) : (
                    <>
                      <XCircle className="w-5 h-5 text-red-400 shrink-0" />
                      <span className="text-red-300">{displayedPlan.constraint_violations} violations</span>
                    </>
                  )
                ) : val.valid ? (
                  <>
                    <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
                    <span className="text-emerald-300">
                      {isAr ? "صالح (0 مخالفات)" : "VALID (0 violations)"}
                    </span>
                  </>
                ) : (
                  <>
                    <XCircle className="w-5 h-5 text-red-400 shrink-0" />
                    <span className="text-red-300">{val.violations_count} violations</span>
                  </>
                )}
              </div>
              <div className="text-xs text-charcoal-300 mt-1">
                {isAlternativeView
                  ? isAr
                    ? "التحقق المستقل الكامل وشهادة N-1 مرتبطان بالخطة الأساسية (primary)."
                    : "Full independent validation & N-1 certificate apply to the primary plan."
                  : `${isAr ? "تكلفة معاد حسابها:" : "Recomputed:"} AED ${Number(val.recomputed_cost_aed).toFixed(2)}`}
              </div>
            </div>

            <div className="rounded-xl bg-charcoal-900 border border-charcoal-800 p-4">
              <div className="text-[11px] uppercase tracking-wider text-charcoal-400">
                {isAr ? "مرونة تعطل الموردين N-1" : "N-1 Supplier Resilience"}
              </div>
              <div className="mt-1 text-2xl font-display font-bold text-white">
                {cert.n_minus_1_resilience.n_minus_1_pass_rate_pct}%
              </div>
              <div className="text-xs text-charcoal-300 mt-1">
                {cert.n_minus_1_resilience.fully_recoverable_count}/{cert.n_minus_1_resilience.tested_active_suppliers}{" "}
                {isAr ? "قابل للاسترداد • المخاطر:" : "recoverable • Risk:"}{" "}
                <span
                  className={
                    cert.disruption_vulnerability === "low"
                      ? "text-emerald-400 font-semibold"
                      : cert.disruption_vulnerability === "moderate"
                      ? "text-amber-300 font-semibold"
                      : "text-red-300 font-semibold"
                  }
                >
                  {cert.disruption_vulnerability.toUpperCase()}
                </span>
              </div>
            </div>
          </div>

          {/* Animated Individual vs. Cooperative Capacity Visualization (Live Computed Quantities Only) */}
          {(() => {
            const reqUnits = Math.max(1, Number(feas.requested_units ?? 0));
            const singleUnits = Math.min(reqUnits, Math.max(0, Number(uplift.max_feasible_single_producer_units ?? 0)));
            const coopUnits = Math.min(reqUnits, Math.max(0, Number(displayedPlan.fulfilled_units ?? 0)));
            const unmetUnits = Math.max(0, reqUnits - coopUnits);
            const singlePct = Math.round((singleUnits / reqUnits) * 100);
            const coopPct = Math.round((coopUnits / reqUnits) * 100);
            const unmetPct = Math.max(0, 100 - coopPct);
            const isFull = coopUnits >= reqUnits && reqUnits > 0;
            const isZero = coopUnits === 0;
            return (
              <div className="rounded-xl bg-charcoal-900 border border-charcoal-800 p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="text-xs font-semibold text-white">
                    {isAr
                      ? "مقارنة السعة الفردية مقابل التلبية التعاونية المحسوبة"
                      : "Computed Individual vs. Cooperative Fulfilment Capacity"}
                  </div>
                  <span
                    className={`px-2 py-0.5 rounded-full text-[11px] font-mono ${
                      isFull
                        ? "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30"
                        : isZero
                        ? "bg-red-500/15 text-red-300 border border-red-500/30"
                        : "bg-amber-500/15 text-amber-200 border border-amber-500/30"
                    }`}
                  >
                    {isFull
                      ? isAr
                        ? `تلبية كاملة (${coopUnits}/${reqUnits})`
                        : `Fully Feasible (${coopUnits}/${reqUnits})`
                      : isZero
                      ? isAr
                        ? `غير قابل للتلبية (0/${reqUnits})`
                        : `Infeasible (0/${reqUnits})`
                      : isAr
                      ? `تلبية جزئية (${coopUnits}/${reqUnits} • عجز ${unmetUnits})`
                      : `Partially Feasible (${coopUnits}/${reqUnits} • ${unmetUnits} Unmet)`}
                  </span>
                </div>

                <div className="space-y-2 text-xs">
                  <div>
                    <div className="flex justify-between text-charcoal-300 mb-1">
                      <span>{isAr ? "أفضل منتج فردي" : "Best Single Producer"}</span>
                      <span className="font-mono text-sand-100">
                        {singleUnits} / {reqUnits} ({singlePct}%)
                      </span>
                    </div>
                    <div className="h-2.5 rounded-full bg-charcoal-800 overflow-hidden">
                      <div
                        className="h-full rounded-full bg-bronze-500 transition-all duration-500"
                        style={{ width: `${singlePct}%` }}
                      />
                    </div>
                  </div>

                  <div>
                    <div className="flex justify-between text-charcoal-300 mb-1">
                      <span>
                        {isAr ? "التلبية التعاونية المحسوبة" : "Cooperative Compiler Allocation"}
                      </span>
                      <span className="font-mono text-sand-100">
                        {coopUnits} / {reqUnits} ({coopPct}%)
                        {unmetUnits > 0
                          ? isAr
                            ? ` • غير ملبى: ${unmetUnits}`
                            : ` • Unmet: ${unmetUnits}`
                          : ""}
                      </span>
                    </div>
                    <div className="h-2.5 rounded-full bg-charcoal-800 overflow-hidden flex">
                      <div
                        className={`h-full transition-all duration-500 ${
                          isFull ? "bg-emerald-500" : isZero ? "bg-red-500" : "bg-amber-400"
                        }`}
                        style={{ width: `${coopPct}%` }}
                      />
                      {unmetPct > 0 && (
                        <div
                          className="h-full bg-charcoal-700/80 border-s border-charcoal-950"
                          style={{ width: `${unmetPct}%` }}
                          title={isAr ? `طلب غير ملبى: ${unmetUnits}` : `Unmet demand: ${unmetUnits} units`}
                        />
                      )}
                    </div>
                  </div>
                </div>
              </div>
            );
          })()}

          {/* Explainable Infeasibility Box (when partial or infeasible) */}
          {!feas.fully_feasible && (
            <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-4 space-y-2">
              <div className="flex items-center gap-2 text-sm font-semibold text-amber-200">
                <AlertTriangle className="w-4 h-4 shrink-0" />
                {isAr
                  ? `تنبيه الجدوى: التلبية القصوى ${feas.max_feasible_cooperative_units} من أصل ${feas.requested_units} (عجز ${feas.unfulfilled_units} وحدة)`
                  : `Explainable Feasibility Notice: Max Feasible ${feas.max_feasible_cooperative_units}/${feas.requested_units} units (${feas.unfulfilled_units} unfulfilled)`}
              </div>
              <ul className="list-disc ps-5 text-xs text-amber-100 space-y-1">
                {feas.infeasibility_reasons.map((r: any, i: number) => (
                  <li key={i}>
                    <span className="font-mono text-amber-300">[{r.code}]</span> {r.detail}
                  </li>
                ))}
              </ul>
              {feas.minimum_adjustments_for_feasibility?.length > 0 && (
                <div className="text-xs text-sand-100 pt-1">
                  <span className="font-semibold text-amber-200">
                    {isAr ? "أقل تعديل مطلوب:" : "Minimum Requirement Adjustment:"}
                  </span>{" "}
                  {feas.minimum_adjustments_for_feasibility
                    .map((a: any) =>
                      `${a.parameter}: ${a.current} → ${a.minimum_required ?? a.maximum_feasible}`
                    )
                    .join(" • ")}
                </div>
              )}
            </div>
          )}

          {/* Step 4 & 5: Plan Mode Selector + Allocation Table + Interactive Disruption Trigger */}
          <div className="rounded-2xl bg-charcoal-900 border border-charcoal-800 p-4 sm:p-5 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <h3 className="font-semibold text-white text-sm">
                {isAr ? "التخصيص التعاوني واختبار ضغط شبكة الموردين" : "Cooperative Allocation & Supply Network Stress Test"}
              </h3>
              <div className="flex flex-wrap gap-1.5">
                {(["primary", "cost_minimized", "balanced", "max_participation"] as const).map((m) => (
                  <button
                    key={m}
                    type="button"
                    onClick={() => {
                      if (m === selectedPlanMode) return;
                      setSelectedPlanMode(m);
                      setHumanAccepted(false);
                      setDecisionStatus("pending");
                    }}
                    className={`px-2.5 py-1 rounded-lg text-[11px] font-mono border ${
                      selectedPlanMode === m
                        ? "bg-bronze-500 text-charcoal-950 border-bronze-400 font-semibold"
                        : "bg-charcoal-950 text-charcoal-300 border-charcoal-700"
                    }`}
                  >
                    {m}
                  </button>
                ))}
              </div>
            </div>

            {excludedIds.length > 0 && (
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg bg-red-500/15 border border-red-500/40 px-3 py-2 text-xs text-red-200">
                <span>
                  <Zap className="w-3.5 h-3.5 inline me-1" />
                  {isAr ? "الموردون المستبعدون في اختبار الضغط:" : "Excluded Suppliers (Stress Test):"} {" "}
                  <span className="font-mono">{excludedIds.join(", ")}</span>
                </span>
                <button
                  type="button"
                  onClick={() => {
                    setExcludedIds([]);
                    runCompile({ excludedIds: [] });
                  }}
                  className="underline text-red-100 hover:text-white"
                >
                  {isAr ? "استعادة جميع الموردين" : "Restore All Suppliers"}
                </button>
              </div>
            )}

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="text-charcoal-400 border-b border-charcoal-800">
                  <tr>
                    <th className="py-2 pe-3">{isAr ? "المنتج / المورد" : "Producer"}</th>
                    <th className="py-2 pe-3">{isAr ? "السلعة" : "SKU"}</th>
                    <th className="py-2 pe-3">{isAr ? "الكمية" : "Units"}</th>
                    <th className="py-2 pe-3">{isAr ? "المهلة" : "Lead"}</th>
                    <th className="py-2 pe-3">{isAr ? "الإجمالي (د.إ)" : "Subtotal (AED)"}</th>
                    <th className="py-2">{isAr ? "محاكاة تعطل" : "Disruption Test"}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-charcoal-800/70">
                  {displayedPlan.allocations.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="py-4 text-center text-charcoal-400">
                        {isAr ? "لا يوجد تخصيص قابل للتلبية ضمن القيود الحالية." : "No feasible allocation under current hard constraints."}
                      </td>
                    </tr>
                  ) : (
                    displayedPlan.allocations.map((a: any, idx: number) => (
                      <tr key={`${a.producer_id}-${a.product_id}-${idx}`}>
                        <td className="py-2 pe-3 font-medium text-white">
                          {a.producer_name_en}
                          {a.is_small_producer && (
                            <span className="ms-1.5 px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-300 text-[10px]">
                              Small/Local
                            </span>
                          )}
                        </td>
                        <td className="py-2 pe-3 text-charcoal-300 font-mono text-[11px]">{a.product_id}</td>
                        <td className="py-2 pe-3 font-semibold text-white">{a.allocated_units}</td>
                        <td className="py-2 pe-3 text-charcoal-300">{a.lead_time_days}d</td>
                        <td className="py-2 pe-3 text-sand-200">
                          AED {Number(a.line_total_aed ?? (a.allocated_units * a.total_unit_fils) / 100).toFixed(2)}
                        </td>
                        <td className="py-2">
                          <button
                            type="button"
                            onClick={() => toggleDisruptedProducer(a.producer_id)}
                            className="px-2 py-1 rounded bg-red-500/15 hover:bg-red-500/25 border border-red-500/40 text-red-200 text-[11px]"
                          >
                            {isAr ? "اختبار فقدان المورد" : "Stress Test Loss"}
                          </button>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>

          {/* Step 8: Cooperative Resilience Certificate (N-1 Matrix & N-2 Summary) */}
          <div className="rounded-2xl bg-charcoal-900 border border-charcoal-800 p-4 sm:p-5 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <h3 className="font-semibold text-white text-sm flex items-center gap-2">
                <ShieldCheck className="w-4 h-4 text-emerald-400 shrink-0" />
                {isAr ? "تقييم المرونة التعاونية (تحليل N-1 و N-2)" : "Cooperative Resilience Assessment (N-1 & N-2 Stress Analysis)"}
              </h3>
              <span className="text-[11px] font-mono text-charcoal-400">
                {isAr ? "هامش الميزانية:" : "Budget Headroom:"}{" "}
                {cert.budget_headroom_aed != null ? `AED ${Number(cert.budget_headroom_aed).toFixed(2)}` : "Open"} •{" "}
                {isAr ? "السعة الاحتياطية:" : "Spare Cap:"} {cert.available_spare_capacity_units}u • HHI{" "}
                {Number(cert.supplier_concentration_hhi).toFixed(3)}
              </span>
            </div>

            <p className="text-[11px] text-charcoal-400 italic">
              {cert.analytical_disclaimer} N-1 pass rate = percentage of active allocated suppliers ({cert.n_minus_1_resilience.tested_active_suppliers}) whose individual loss still allows full requested order recovery under hard constraints.
            </p>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="text-charcoal-400 border-b border-charcoal-800">
                  <tr>
                    <th className="py-2 pe-3">{isAr ? "اختبار فقدان المورد (N-1)" : "N-1 Removed Active Supplier"}</th>
                    <th className="py-2 pe-3">{isAr ? "قابل للاسترداد الكامل؟" : "Full Recovery?"}</th>
                    <th className="py-2 pe-3">{isAr ? "الوحدات الملباة" : "Recovered Units"}</th>
                    <th className="py-2 pe-3">{isAr ? "فرق التكلفة (د.إ)" : "Recovery Cost Delta"}</th>
                    <th className="py-2">{isAr ? "استقرار التخصيص" : "Allocation Stability"}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-charcoal-800/70">
                  {cert.n_minus_1_resilience.per_supplier_results.map((row: any) => (
                    <tr key={row.removed_producer_id}>
                      <td className="py-2 pe-3 text-white font-medium">{row.removed_producer_name}</td>
                      <td className="py-2 pe-3">
                        {row.recoverable_full_order ? (
                          <span className="text-emerald-400 font-semibold">Yes</span>
                        ) : (
                          <span className="text-red-300 font-semibold">No (-{row.shortfall_units}u)</span>
                        )}
                      </td>
                      <td className="py-2 pe-3 text-charcoal-200">{row.fulfilled_units}</td>
                      <td className="py-2 pe-3 text-sand-200">
                        {row.recovery_cost_delta_aed != null
                          ? `${row.recovery_cost_delta_aed >= 0 ? "+" : ""}AED ${Number(row.recovery_cost_delta_aed).toFixed(2)}`
                          : "Infeasible"}
                      </td>
                      <td className="py-2 text-charcoal-200">{Math.round(row.allocation_stability * 100)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {cert.n_minus_2_top_suppliers && (
              <div className="text-xs text-charcoal-300 bg-charcoal-950 rounded-lg px-3 py-2 border border-charcoal-800">
                <span className="font-semibold text-white">N-2 Top-2 Simultaneous Outage:</span>{" "}
                {cert.n_minus_2_top_suppliers.recoverable_full_order
                  ? `Recoverable (${cert.n_minus_2_top_suppliers.fulfilled_units} units, delta AED ${cert.n_minus_2_top_suppliers.recovery_cost_delta_aed})`
                  : `Partial/Infeasible (${cert.n_minus_2_top_suppliers.fulfilled_units} units, shortfall ${cert.n_minus_2_top_suppliers.shortfall_units})`}
              </div>
            )}
          </div>

          {/* Step 9: Explicit Human Approval / Rejection Gate */}
          <div className="rounded-2xl bg-charcoal-900 border border-charcoal-800 p-4 sm:p-5 space-y-3">
            <h3 className="font-semibold text-white text-sm">
              {isAr ? "بوابة الاعتماد البشري (إلزامية)" : "Human-in-the-Loop Governance Gate (Required)"}
            </h3>
            <label className="flex items-start gap-2 text-xs text-charcoal-200 cursor-pointer">
              <input
                type="checkbox"
                checked={humanAccepted}
                onChange={(e) => setHumanAccepted(e.target.checked)}
                className="mt-0.5 rounded border-charcoal-600"
              />
              <span>
                {isAr
                  ? "أؤكد مراجعة نتائج التحقق المستقل وتقييم المرونة N-1 وأي عجز جزئي أو فروق استرداد قبل اعتماد سيناريو المشتريات المرجعي هذا."
                  : "I confirm I have reviewed independent constraint validation, N-1 resilience assessment, and any partial fulfilment or recovery deltas before approving this reference procurement scenario."}
              </span>
            </label>
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                disabled={!humanAccepted || displayedPlan.fulfilled_units === 0}
                onClick={() => setDecisionStatus("approved")}
                className="px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-charcoal-950 font-semibold text-xs disabled:opacity-40"
              >
                {isAr ? "اعتماد الخطة المقترحة" : "Approve Proposed Plan"}
              </button>
              <button
                type="button"
                onClick={() => setDecisionStatus("rejected")}
                className="px-4 py-2 rounded-xl bg-charcoal-800 hover:bg-charcoal-700 text-sand-100 font-medium text-xs border border-charcoal-700"
              >
                {isAr ? "رفض الخطة" : "Reject Plan"}
              </button>
              {decisionStatus === "approved" && (
                <span className="text-xs font-semibold text-emerald-400">
                  {isAr ? "✓ تم تسجيل الاعتماد البشري لسيناريو المشتريات المرجعي" : "✓ Human approval recorded for reference procurement scenario"}
                </span>
              )}
              {decisionStatus === "rejected" && (
                <span className="text-xs font-semibold text-amber-300">
                  {isAr ? "✕ تم رفض الخطة — لم يتم الالتزام بأي تخصيص" : "✕ Plan rejected — zero commitment recorded"}
                </span>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
