"use client";

import React, { useState, useCallback, useMemo } from "react";
import {
  ArrowRight,
  CheckCircle2,
  AlertTriangle,
  UserX,
  Undo2,
  RotateCcw,
  ShieldCheck,
  Store,
  Compass,
  Cpu,
  Play,
  Info,
  Quote,
  Loader2,
  ToggleLeft,
  ToggleRight,
} from "lucide-react";
import { useLang } from "@/lib/i18n";
import { api } from "@/lib/api";
import type { ExperienceMode } from "@/components/Navbar";

interface JudgeOrderSheetProps {
  onNavigate: (mode: ExperienceMode) => void;
  onOpenVideo: () => void;
  onOpenAboutData: () => void;
}

type ScenarioKey = "flagship180" | "strict200";

interface OrderLine {
  product_id: string;
  name_en: string;
  name_ar: string;
  unit_en: string;
  unit_ar: string;
  quantity: number;
}

const FLAGSHIP_180_LINES: OrderLine[] = [
  {
    product_id: "prod-sku-date-box",
    name_en: "Premium Emirati Date Gift Box (1kg)",
    name_ar: "صندوق هدايا التمور الإماراتية الفاخرة (١ كجم)",
    unit_en: "boxes",
    unit_ar: "صندوق",
    quantity: 100,
  },
  {
    product_id: "prod-sku-sidr-honey",
    name_en: "Al Dhafra Raw Sidr Desert Honey (500g)",
    name_ar: "عسل سدر صحراء الظفرة الطبيعي (٥٠٠ جم)",
    unit_en: "jars",
    unit_ar: "عبوة",
    quantity: 40,
  },
  {
    product_id: "prod-sku-gahwa",
    name_en: "Emirati Cardamom & Saffron Gahwa (500g)",
    name_ar: "قهوة إماراتية بالهيل والزعفران (٥٠٠ جم)",
    unit_en: "tins",
    unit_ar: "علبة",
    quantity: 40,
  },
];

const STRICT_200_LINES: OrderLine[] = [
  {
    product_id: "prod-sku-date-box",
    name_en: "Premium Emirati Date Gift Box (1kg)",
    name_ar: "صندوق هدايا التمور الإماراتية الفاخرة (١ كجم)",
    unit_en: "boxes",
    unit_ar: "صندوق",
    quantity: 200,
  },
];

function fmtAed(val: number | null | undefined): string {
  if (val == null || Number.isNaN(val)) return "AED 0.00";
  return `AED ${Number(val).toLocaleString("en-US", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
}

export function JudgeOrderSheet({
  onNavigate,
  onOpenVideo,
  onOpenAboutData,
}: JudgeOrderSheetProps) {
  const { lang } = useLang();
  const isAr = lang === "ar";

  const [scenario, setScenario] = useState<ScenarioKey>("flagship180");
  const [baselineResult, setBaselineResult] = useState<any | null>(null);
  const [revisedResult, setRevisedResult] = useState<any | null>(null);
  const [excludedIds, setExcludedIds] = useState<string[]>([]);
  const [selectedProducerId, setSelectedProducerId] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [buyerDecision, setBuyerDecision] = useState<"pending" | "approved" | "renegotiate">("pending");
  const [pausedProducerId, setPausedProducerId] = useState<string | null>(null);
  const [togglingProducer, setTogglingProducer] = useState(false);

  const activeLines = scenario === "flagship180" ? FLAGSHIP_180_LINES : STRICT_200_LINES;
  const activeBudget = scenario === "flagship180" ? 14000 : 8500;
  const activeDeadline = 5;

  const compileForScenario = useCallback(
    async (
      scen: ScenarioKey,
      excluded: string[] = [],
      isBaseline = false
    ) => {
      setLoading(true);
      setErrorMsg(null);
      const lines = scen === "flagship180" ? FLAGSHIP_180_LINES : STRICT_200_LINES;
      const budget = scen === "flagship180" ? 14000 : 8500;
      try {
        const res = await api.compileOpportunity({
          items: lines.map((l) => ({ product_id: l.product_id, quantity: l.quantity })),
          deadline_days: activeDeadline,
          budget_aed: budget,
          enforce_hard_budget: true,
          excluded_producer_ids: excluded,
        });
        if (isBaseline) {
          setBaselineResult(res);
          setRevisedResult(null);
          setExcludedIds([]);
          setBuyerDecision("pending");
          const firstAlloc = res?.primary_plan?.allocations?.[0];
          setSelectedProducerId(firstAlloc ? firstAlloc.producer_id : null);
        } else {
          setRevisedResult(res);
          setExcludedIds(excluded);
          setBuyerDecision("pending");
        }
      } catch (e: any) {
        setErrorMsg(e?.message || "Failed to compile procurement scenario.");
      } finally {
        setLoading(false);
      }
    },
    []
  );

  const handleSwitchScenario = useCallback(
    (next: ScenarioKey) => {
      setScenario(next);
      setBaselineResult(null);
      setRevisedResult(null);
      setExcludedIds([]);
      setSelectedProducerId(null);
      setBuyerDecision("pending");
      setErrorMsg(null);
    },
    []
  );

  const handleMarkUnavailable = useCallback(
    async (producerId: string) => {
      if (!baselineResult) return;
      await compileForScenario(scenario, [producerId], false);
    },
    [baselineResult, compileForScenario, scenario]
  );

  const handleUndoDisruption = useCallback(() => {
    setRevisedResult(null);
    setExcludedIds([]);
    setBuyerDecision("pending");
  }, []);

  const handleResetAll = useCallback(async () => {
    if (pausedProducerId) {
      try {
        await api.setProducerAvailability(pausedProducerId, true);
      } catch {
        // ignore cleanup error
      }
      setPausedProducerId(null);
    }
    await compileForScenario(scenario, [], true);
  }, [compileForScenario, pausedProducerId, scenario]);

  // Producer E2E flow: toggle real availability in isolated session & recompile order
  const handleToggleProducerAvailability = useCallback(
    async (producerId: string) => {
      if (!baselineResult) return;
      setTogglingProducer(true);
      setErrorMsg(null);
      try {
        const currentlyPaused = pausedProducerId === producerId;
        if (currentlyPaused) {
          await api.setProducerAvailability(producerId, true);
          setPausedProducerId(null);
          await compileForScenario(scenario, [], true);
        } else {
          if (pausedProducerId) {
            await api.setProducerAvailability(pausedProducerId, true);
          }
          await api.setProducerAvailability(producerId, false);
          setPausedProducerId(producerId);
          await compileForScenario(scenario, [], false);
        }
      } catch (e: any) {
        setErrorMsg(e?.message || "Could not update producer availability.");
      } finally {
        setTogglingProducer(false);
      }
    },
    [baselineResult, compileForScenario, pausedProducerId, scenario]
  );

  const activeResult = revisedResult ?? baselineResult;
  const isDisrupted = Boolean(revisedResult);

  // Build diff map between baseline and revised allocations
  const diffRows = useMemo(() => {
    if (!baselineResult) return [];
    const baseAllocs: any[] = baselineResult.primary_plan?.allocations ?? [];
    const revAllocs: any[] = revisedResult?.primary_plan?.allocations ?? baseAllocs;

    const baseMap = new Map<string, any>();
    for (const a of baseAllocs) {
      baseMap.set(`${a.producer_id}::${a.product_id}`, a);
    }
    const revMap = new Map<string, any>();
    for (const a of revAllocs) {
      revMap.set(`${a.producer_id}::${a.product_id}`, a);
    }

    const keys = new Set<string>([...baseMap.keys(), ...revMap.keys()]);
    const rows: {
      key: string;
      producer_id: string;
      producer_name: string;
      town: string;
      is_small: boolean;
      product_id: string;
      product_name: string;
      lead_time_days: number;
      net_capacity: number;
      base_units: number;
      rev_units: number;
      delta_units: number;
      line_cost_aed: number;
      status: "dropped" | "increased" | "added" | "reduced" | "unchanged";
    }[] = [];

    for (const k of keys) {
      const b = baseMap.get(k);
      const r = revMap.get(k);
      const src = r ?? b;
      const baseUnits = b ? Number(b.allocated_units) : 0;
      const revUnits = r ? Number(r.allocated_units) : 0;
      const delta = revUnits - baseUnits;
      let status: "dropped" | "increased" | "added" | "reduced" | "unchanged" = "unchanged";
      if (isDisrupted) {
        if (baseUnits > 0 && revUnits === 0) status = "dropped";
        else if (baseUnits === 0 && revUnits > 0) status = "added";
        else if (delta > 0) status = "increased";
        else if (delta < 0) status = "reduced";
      }
      rows.push({
        key: k,
        producer_id: src.producer_id,
        producer_name: src.producer_name_en,
        town: src.town_en,
        is_small: Boolean(src.is_small_producer),
        product_id: src.product_id,
        product_name: src.product_name_en,
        lead_time_days: Number(src.lead_time_days),
        net_capacity: Number(src.net_capacity),
        base_units: baseUnits,
        rev_units: revUnits,
        delta_units: delta,
        line_cost_aed: Number(src.line_cost_fils ?? 0) / 100.0,
        status,
      });
    }

    // Sort: dropped first, then changed, then unchanged
    const rank = { dropped: 0, added: 1, increased: 2, reduced: 3, unchanged: 4 };
    rows.sort((a, b) => rank[a.status] - rank[b.status] || b.rev_units - a.rev_units);
    return rows;
  }, [baselineResult, revisedResult, isDisrupted]);

  const selectedProducerRows = useMemo(
    () => diffRows.filter((r) => r.producer_id === selectedProducerId),
    [diffRows, selectedProducerId]
  );

  const droppedRows = useMemo(
    () => diffRows.filter((r) => r.status === "dropped"),
    [diffRows]
  );

  const coveringRows = useMemo(
    () => diffRows.filter((r) => r.status === "added" || r.status === "increased"),
    [diffRows]
  );

  const promiseDecision =
    baselineResult?.cooperative_resilience_certificate?.buyer_promise_decision ?? null;

  return (
    <div className="bg-sand-50 text-palm-950">
      {/* 1. Opening Hero: One Buyer, One Order */}
      <section className="border-b border-sand-200 bg-gradient-to-b from-sand-100/80 via-sand-50 to-sand-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-8 sm:py-12">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-5">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-bronze-100 border border-bronze-400/50 text-[11px] font-mono text-sand-950">
              <span>
                {isAr
                  ? "سيناريو مشتريات محاكاة • بيانات مرجعية (seed=42)"
                  : "Synthetic procurement scenario • Verified seed-42 fixture"}
              </span>
            </div>

            {/* Separate scenario toggle (never conflating 180-unit flagship with 200-box strict budget) */}
            <div className="inline-flex flex-wrap items-center gap-0.5 rounded-lg bg-white border border-sand-300 p-0.5 text-xs max-w-full">
              <button
                type="button"
                onClick={() => handleSwitchScenario("flagship180")}
                className={`px-2.5 py-1 rounded-md font-medium transition-colors ${
                  scenario === "flagship180"
                    ? "bg-palm-900 text-sand-50"
                    : "text-palm-900 hover:bg-sand-100"
                }`}
              >
                {isAr ? "طلب 180 وحدة (متعدد المكونات)" : "180-Unit Flagship Order"}
              </button>
              <button
                type="button"
                onClick={() => handleSwitchScenario("strict200")}
                className={`px-2.5 py-1 rounded-md font-medium transition-colors ${
                  scenario === "strict200"
                    ? "bg-palm-900 text-sand-50"
                    : "text-palm-900 hover:bg-sand-100"
                }`}
              >
                {isAr ? "200 صندوق • ميزانية 8,500" : "200-Box Strict AED 8,500"}
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 lg:gap-8 items-start">
            {/* Left: The Exact Question & Primary Action */}
            <div className="lg:col-span-7 space-y-4">
              <h1 className="font-display text-3xl sm:text-5xl font-semibold tracking-tight leading-[1.08] text-palm-950">
                {scenario === "flagship180"
                  ? isAr
                    ? "مشتري يحتاج 180 وحدة. منتج واحد يستطيع توفير 100 فقط. هل يستطيع ستة منتجين تلبية الطلب؟"
                    : "A buyer needs 180 units. One producer can supply 100. Can six producers fill the order?"
                  : isAr
                  ? "مشتري يحتاج 200 صندوق تمر بميزانية صارمة 8,500 درهم خلال 5 أيام."
                  : "A buyer needs 200 date boxes under a strict AED 8,500 budget in 5 days."}
              </h1>

              <p className="text-sm sm:text-base text-sand-900 max-w-2xl leading-relaxed">
                {isAr
                  ? "تحول LiwaLink Nexus طلبات المشتريات الكبيرة إلى تخصيص تعاوني موثّق رياضياً عبر مزارع وحرفيي الظفرة — مع إظهار حصة كل منتج وما يمكن للمشتري التعهد به إذا تعطل أحد الموردين."
                  : "LiwaLink Nexus turns commercial orders too large for one Al Dhafra farm into a verified cooperative allocation — showing each producer's exact share and what the buyer can still promise if a supplier drops out."}
              </p>

              <div className="flex flex-wrap items-center gap-3 pt-1">
                <button
                  type="button"
                  disabled={loading}
                  onClick={() => compileForScenario(scenario, [], true)}
                  className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-palm-900 hover:bg-palm-800 text-sand-50 font-semibold text-sm shadow-sm transition-colors disabled:opacity-60"
                >
                  {loading ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <ArrowRight className="w-4 h-4 rtl:rotate-180" />
                  )}
                  <span>{isAr ? "ابنِ هذا الطلب الآن" : "Build this order"}</span>
                </button>

                <button
                  type="button"
                  onClick={onOpenVideo}
                  className="inline-flex items-center gap-2 px-4 py-3 rounded-xl bg-white hover:bg-sand-100 border border-sand-300 text-palm-950 font-medium text-sm transition-colors"
                >
                  <Play className="w-4 h-4 text-bronze-600" />
                  <span>{isAr ? "شاهد العرض" : "Watch showcase"}</span>
                </button>

                <button
                  type="button"
                  onClick={onOpenAboutData}
                  className="inline-flex items-center gap-1.5 text-xs font-medium text-sand-700 hover:text-palm-950 underline underline-offset-4"
                >
                  <Info className="w-3.5 h-3.5" />
                  <span>{isAr ? "حول البيانات المحاكاة" : "About synthetic data"}</span>
                </button>
              </div>
            </div>

            {/* Right: Readable Order Brief Card (Before Clicking) */}
            <div className="lg:col-span-5 rounded-2xl bg-white border border-sand-300 p-5 shadow-sm space-y-4">
              <div className="flex items-center justify-between gap-2 border-b border-sand-200 pb-3">
                <div>
                  <div className="text-[11px] font-mono uppercase tracking-wider text-bronze-700">
                    {isAr ? "ملخص طلب المشتري" : "BUYER ORDER BRIEF"}
                  </div>
                  <div className="text-xs text-sand-700 mt-0.5">
                    {isAr
                      ? `الموعد: ${activeDeadline} أيام • الميزانية القصوى: ${fmtAed(activeBudget)}`
                      : `Deadline: ${activeDeadline} days • Hard Budget: ${fmtAed(activeBudget)}`}
                  </div>
                </div>
                <span className="px-2 py-0.5 rounded-md bg-sand-100 border border-sand-200 text-[10px] font-mono text-sand-900">
                  {isAr ? "سيناريو محاكاة" : "Synthetic scenario"}
                </span>
              </div>

              <ul className="divide-y divide-sand-100 text-sm">
                {activeLines.map((line) => (
                  <li key={line.product_id} className="py-2 flex items-center justify-between gap-3">
                    <span className="text-palm-950 font-medium">
                      {isAr ? line.name_ar : line.name_en}
                    </span>
                    <span className="font-mono text-xs font-semibold text-palm-900 shrink-0">
                      {line.quantity} {isAr ? line.unit_ar : line.unit_en}
                    </span>
                  </li>
                ))}
              </ul>

              {scenario === "flagship180" ? (
                <div className="rounded-xl bg-sand-100/90 border border-sand-200 p-3 grid grid-cols-3 gap-2 text-center">
                  <div>
                    <div className="text-[10px] font-mono uppercase text-sand-700">
                      {isAr ? "المطلوب" : "Requested"}
                    </div>
                    <div className="font-display text-2xl font-bold text-palm-950">180</div>
                  </div>
                  <div>
                    <div className="text-[10px] font-mono uppercase text-sand-700">
                      {isAr ? "أقصى منتج واحد" : "Single Limit"}
                    </div>
                    <div className="font-display text-2xl font-bold text-bronze-700">100</div>
                  </div>
                  <div>
                    <div className="text-[10px] font-mono uppercase text-sand-700">
                      {isAr ? "العجز الفردي" : "Shortfall"}
                    </div>
                    <div className="font-display text-2xl font-bold text-red-700">-80</div>
                  </div>
                </div>
              ) : (
                <div className="rounded-xl bg-sand-100/90 border border-sand-200 p-3 grid grid-cols-2 gap-2 text-center">
                  <div>
                    <div className="text-[10px] font-mono uppercase text-sand-700">
                      {isAr ? "المطلوب" : "Requested"}
                    </div>
                    <div className="font-display text-2xl font-bold text-palm-950">200 boxes</div>
                  </div>
                  <div>
                    <div className="text-[10px] font-mono uppercase text-sand-700">
                      {isAr ? "سقف الميزانية" : "Strict Cap"}
                    </div>
                    <div className="font-display text-2xl font-bold text-bronze-700">AED 8,500</div>
                  </div>
                </div>
              )}
            </div>
          </div>

          {errorMsg && (
            <div className="mt-4 rounded-xl bg-red-50 border border-red-200 p-3 text-xs text-red-800">
              {errorMsg}
            </div>
          )}
        </div>
      </section>

      {/* 2. Live Order Sheet + Disruption Recovery + My Share + Buyer Takeaway */}
      {activeResult && (
        <section className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
          {/* Top Outcome Strip (always paired with Synthetic procurement scenario label) */}
          <div className="rounded-2xl bg-charcoal-950 text-sand-50 border border-charcoal-800 p-5 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-2">
                <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  {activeResult.independent_validation?.valid
                    ? isAr
                      ? "تم التحقق المستقل (0 مخالفات)"
                      : "Independently Validated (0 Violations)"
                    : "Validation Flag"}
                </span>
                <span className="text-[11px] font-mono text-bronze-400">
                  {isAr ? "سيناريو مشتريات محاكاة" : "Synthetic procurement scenario"}
                </span>
              </div>

              <div className="flex items-center gap-2">
                {isDisrupted && (
                  <button
                    type="button"
                    onClick={handleUndoDisruption}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-charcoal-800 hover:bg-charcoal-700 text-xs font-medium text-sand-100 border border-charcoal-700"
                  >
                    <Undo2 className="w-3.5 h-3.5" />
                    {isAr ? "تراجع عن التعطل" : "Undo"}
                  </button>
                )}
                <button
                  type="button"
                  onClick={handleResetAll}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-charcoal-900 hover:bg-charcoal-800 text-xs font-medium text-charcoal-300 border border-charcoal-700"
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                  {isAr ? "إعادة الضبط" : "Reset"}
                </button>
              </div>
            </div>

            <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
              <div className="rounded-xl bg-charcoal-900 border border-charcoal-800 p-3.5">
                <div className="text-[10px] font-mono uppercase text-charcoal-400">
                  {isAr ? "الوحدات القابلة للتسليم" : "Deliverable Complete Units"}
                </div>
                <div className="font-display text-3xl font-bold text-white mt-1">
                  {activeResult.primary_plan.fulfilled_units} / {activeResult.feasibility_assessment.requested_units}
                </div>
                <div className="text-xs text-charcoal-300 mt-0.5">
                  {activeResult.feasibility_assessment.unfulfilled_units === 0
                    ? isAr
                      ? "تلبية كاملة • 0 متبقية"
                      : "Full order filled • 0 remaining"
                    : isAr
                    ? `عجز ${activeResult.feasibility_assessment.unfulfilled_units} وحدة`
                    : `${activeResult.feasibility_assessment.unfulfilled_units} units short`}
                </div>
              </div>

              <div className="rounded-xl bg-charcoal-900 border border-charcoal-800 p-3.5">
                <div className="text-[10px] font-mono uppercase text-charcoal-400">
                  {isAr ? "فردي مقابل تعاوني" : "Single vs. Cooperative"}
                </div>
                <div className="font-display text-3xl font-bold text-emerald-400 mt-1">
                  +{activeResult.cooperative_opportunity_uplift.uplift_units}
                </div>
                <div className="text-xs text-charcoal-300 mt-0.5">
                  {isAr
                    ? `${activeResult.cooperative_opportunity_uplift.max_feasible_single_producer_units} فردي ← ${activeResult.cooperative_opportunity_uplift.max_feasible_cooperative_units} تعاوني`
                    : `${activeResult.cooperative_opportunity_uplift.max_feasible_single_producer_units} single → ${activeResult.cooperative_opportunity_uplift.max_feasible_cooperative_units} coop`}
                </div>
              </div>

              <div className="rounded-xl bg-charcoal-900 border border-charcoal-800 p-3.5">
                <div className="text-[10px] font-mono uppercase text-charcoal-400">
                  {isAr ? "قيمة الطلب المحاكاة" : "Simulated Order Cost"}
                </div>
                <div className="font-display text-2xl sm:text-3xl font-bold text-white mt-1">
                  {fmtAed(activeResult.primary_plan.total_cost_aed)}
                </div>
                <div className="text-xs text-charcoal-300 mt-0.5">
                  {isAr
                    ? `متبقي من الميزانية: ${fmtAed(activeBudget - activeResult.primary_plan.total_cost_aed)}`
                    : `Budget headroom: ${fmtAed(activeBudget - activeResult.primary_plan.total_cost_aed)}`}
                </div>
              </div>

              <div className="rounded-xl bg-charcoal-900 border border-charcoal-800 p-3.5">
                <div className="text-[10px] font-mono uppercase text-charcoal-400">
                  {isAr ? "المنتجون المشاركون" : "Participating Producers"}
                </div>
                <div className="font-display text-3xl font-bold text-bronze-400 mt-1">
                  {new Set((activeResult.primary_plan.allocations ?? []).map((a: any) => a.producer_id)).size}
                </div>
                <div className="text-xs text-charcoal-300 mt-0.5">
                  {isAr ? `خلال ${activeDeadline} أيام` : `Within ${activeDeadline}-day deadline`}
                </div>
              </div>
            </div>
          </div>

          {/* 3. Signature Disruption Recovery Diff Banner (shown whenever a supplier is marked unavailable or paused) */}
          {isDisrupted && baselineResult && (
            <div className="rounded-2xl border-2 border-bronze-500/70 bg-amber-50/90 p-5 space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="flex items-start gap-2.5">
                  <AlertTriangle className="w-5 h-5 text-bronze-700 shrink-0 mt-0.5" />
                  <div>
                    <h2 className="font-display text-2xl font-semibold text-palm-950">
                      {isAr
                        ? "مقارنة الطلب الأصلي مقابل الطلب المعدّل بعد التعطل"
                        : "Original vs. Revised Order After Supplier Unavailability"}
                    </h2>
                    <p className="text-xs sm:text-sm text-sand-900 mt-0.5">
                      {droppedRows.length > 0
                        ? isAr
                          ? `المورد المتعطل: ${droppedRows.map((d) => `${d.producer_name} (${d.base_units} وحدة)`).join("، ")}`
                          : `Supplier unavailable: ${droppedRows.map((d) => `${d.producer_name} (was supplying ${d.base_units} × ${d.product_name})`).join("; ")}`
                        : isAr
                        ? "تم تحديث توفر المورد وإعادة الحساب عبر المحرك والمدقق المستقل."
                        : "Supplier availability updated and recalculated through the solver and independent validator."}
                    </p>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={handleUndoDisruption}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-white border border-sand-300 text-xs font-semibold text-palm-950 hover:bg-sand-100"
                >
                  <Undo2 className="w-3.5 h-3.5" />
                  {isAr ? "تراجع" : "Undo disruption"}
                </button>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-xs sm:text-sm">
                <div className="rounded-xl bg-white border border-sand-200 p-3.5">
                  <div className="text-[10px] font-mono uppercase text-sand-700">
                    {isAr ? "الأصلي ← المعدّل" : "Original → Revised Deliverable"}
                  </div>
                  <div className="font-display text-2xl font-bold text-palm-950 mt-1">
                    {baselineResult.primary_plan.fulfilled_units} →{" "}
                    <span
                      className={
                        revisedResult.feasibility_assessment.unfulfilled_units > 0
                          ? "text-red-700"
                          : "text-emerald-700"
                      }
                    >
                      {revisedResult.primary_plan.fulfilled_units}
                    </span>{" "}
                    / {revisedResult.feasibility_assessment.requested_units}
                  </div>
                  <div className="text-xs text-sand-900 mt-1">
                    {revisedResult.feasibility_assessment.unfulfilled_units > 0
                      ? isAr
                        ? `عجز بارز: ${revisedResult.feasibility_assessment.unfulfilled_units} وحدة غير مغطاة ضمن نفس الموعد`
                        : `Prominent shortfall: ${revisedResult.feasibility_assessment.unfulfilled_units} units cannot be covered by day ${activeDeadline}`
                      : isAr
                      ? "تم تعويض كامل الوحدات ضمن نفس الموعد والميزانية"
                      : `Full order recovered within the same ${activeDeadline}-day deadline & budget`}
                  </div>
                </div>

                <div className="rounded-xl bg-white border border-sand-200 p-3.5">
                  <div className="text-[10px] font-mono uppercase text-sand-700">
                    {isAr ? "التغير في التكلفة" : "Cost Change (Synthetic)"}
                  </div>
                  {(() => {
                    const delta =
                      Number(revisedResult.primary_plan.total_cost_aed) -
                      Number(baselineResult.primary_plan.total_cost_aed);
                    return (
                      <>
                        <div className="font-display text-2xl font-bold text-palm-950 mt-1">
                          {delta >= 0 ? "+" : ""}
                          {fmtAed(delta)}
                        </div>
                        <div className="text-xs text-sand-900 mt-1">
                          {fmtAed(baselineResult.primary_plan.total_cost_aed)} →{" "}
                          {fmtAed(revisedResult.primary_plan.total_cost_aed)}
                        </div>
                      </>
                    );
                  })()}
                </div>

                <div className="rounded-xl bg-white border border-sand-200 p-3.5">
                  <div className="text-[10px] font-mono uppercase text-sand-700">
                    {isAr ? "من يغطي النقص؟" : "Covering Producers"}
                  </div>
                  {coveringRows.length > 0 ? (
                    <ul className="mt-1 space-y-1 text-xs text-palm-950">
                      {coveringRows.map((c) => (
                        <li key={c.key} className="font-medium">
                          {c.producer_name}:{" "}
                          <span className="font-mono text-emerald-700">
                            +{c.delta_units}u
                          </span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="mt-1 text-xs text-red-700 font-medium">
                      {isAr
                        ? "لا توجد سعة بديلة كافية ضمن القيود الحالية."
                        : "No alternate supplier has remaining capacity under current constraints."}
                    </p>
                  )}
                </div>
              </div>

              {/* Explicit Buyer Approval / Renegotiation Decision */}
              <div className="rounded-xl bg-white border border-sand-300 p-3.5 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="text-xs sm:text-sm text-palm-950">
                  <span className="font-semibold">
                    {isAr ? "قرار المشتري المطلوب:" : "Buyer action required:"}
                  </span>{" "}
                  {revisedResult.feasibility_assessment.unfulfilled_units > 0
                    ? isAr
                      ? `الموافقة على تسليم ${revisedResult.primary_plan.fulfilled_units} وحدة أو إعادة التفاوض على عجز ${revisedResult.feasibility_assessment.unfulfilled_units} وحدة.`
                      : `Approve partial delivery of ${revisedResult.primary_plan.fulfilled_units} units or renegotiate the ${revisedResult.feasibility_assessment.unfulfilled_units}-unit shortfall.`
                    : isAr
                    ? "مراجعة التخصيص المعدّل وتكلفة الاسترداد قبل الموافقة على التعديل."
                    : "Review the revised producer allocation and cost change before approving."}
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <button
                    type="button"
                    onClick={() => setBuyerDecision("approved")}
                    className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${
                      buyerDecision === "approved"
                        ? "bg-emerald-700 text-white"
                        : "bg-palm-900 text-sand-50 hover:bg-palm-800"
                    }`}
                  >
                    {buyerDecision === "approved"
                      ? isAr
                        ? "تمت الموافقة (محاكاة)"
                        : "Approved (Scenario)"
                      : isAr
                      ? "اعتماد الخطة المعدلة"
                      : "Approve revised order"}
                  </button>
                  <button
                    type="button"
                    onClick={() => setBuyerDecision("renegotiate")}
                    className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition-colors ${
                      buyerDecision === "renegotiate"
                        ? "bg-amber-700 text-white border-amber-700"
                        : "bg-white text-palm-950 border-sand-300 hover:bg-sand-100"
                    }`}
                  >
                    {buyerDecision === "renegotiate"
                      ? isAr
                        ? "قيد إعادة التفاوض"
                        : "Flagged to renegotiate"
                      : isAr
                      ? "إعادة تفاوض"
                      : "Renegotiate"}
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Main 2-Column Workspace: Readable Order Sheet + Selected Producer "My Share" */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
            {/* Readable Order Sheet (One row per producer; zero horizontal scroll on mobile via responsive card rows) */}
            <div className="lg:col-span-8 rounded-2xl bg-white border border-sand-300 overflow-hidden shadow-sm">
              <div className="px-4 sm:px-5 py-4 border-b border-sand-200 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="font-display text-2xl font-semibold text-palm-950">
                    {isAr ? "ورقة الطلب التعاونية" : "Cooperative Order Sheet"}
                  </h2>
                  <p className="text-xs text-sand-700">
                    {isAr
                      ? "اختر أي منتج لإبراز خطوطه، أو اضغط «غير متاح» لاختبار التعطل فوراً."
                      : "Select any producer row to inspect their share, or mark a supplier unavailable to recalculate live."}
                  </p>
                </div>
                <span className="text-[11px] font-mono text-sand-700">
                  {isAr ? "سيناريو مشتريات محاكاة" : "Synthetic procurement scenario"}
                </span>
              </div>

              {/* Desktop Table (md+) */}
              <div className="hidden md:block">
                <table className="w-full text-start text-sm">
                  <thead className="bg-sand-100/80 text-[11px] font-mono uppercase text-sand-700 border-b border-sand-200">
                    <tr>
                      <th className="px-4 py-2.5 text-start">{isAr ? "المنتج" : "Producer"}</th>
                      <th className="px-3 py-2.5 text-start">{isAr ? "الصنف" : "Component"}</th>
                      <th className="px-3 py-2.5 text-end">{isAr ? "الكمية" : "Allocated"}</th>
                      <th className="px-3 py-2.5 text-end">{isAr ? "المهلة / السعة" : "Lead / Cap"}</th>
                      <th className="px-3 py-2.5 text-end">{isAr ? "القيمة" : "Subtotal"}</th>
                      <th className="px-4 py-2.5 text-end">{isAr ? "اختبار التعطل" : "Disruption"}</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-sand-100">
                    {diffRows.map((row) => {
                      const isSelected = selectedProducerId === row.producer_id;
                      const isChanged = row.status !== "unchanged";
                      return (
                        <tr
                          key={row.key}
                          onClick={() => setSelectedProducerId(row.producer_id)}
                          className={`cursor-pointer transition-colors ${
                            isChanged ? "liwa-row-changed" : ""
                          } ${
                            row.status === "dropped"
                              ? "bg-red-50/70 text-red-900"
                              : isSelected
                              ? "bg-bronze-100/50"
                              : "hover:bg-sand-50"
                          }`}
                        >
                          <td className="px-4 py-3">
                            <div className="font-semibold text-palm-950 flex items-center gap-1.5">
                              <span>{row.producer_name}</span>
                              {row.is_small && (
                                <span className="px-1.5 py-0.5 rounded bg-palm-100 text-palm-800 text-[10px] font-mono">
                                  {isAr ? "محلي" : "Small"}
                                </span>
                              )}
                            </div>
                            <div className="text-[11px] text-sand-700">{row.town}</div>
                          </td>
                          <td className="px-3 py-3 text-xs text-sand-900">{row.product_name}</td>
                          <td className="px-3 py-3 text-end font-mono font-semibold">
                            {row.status === "dropped" ? (
                              <span className="text-red-700 line-through">{row.base_units}</span>
                            ) : (
                              <span>{row.rev_units}</span>
                            )}
                            {isDisrupted && row.delta_units !== 0 && (
                              <div
                                className={`text-[10px] ${
                                  row.delta_units > 0 ? "text-emerald-700" : "text-red-700"
                                }`}
                              >
                                {row.delta_units > 0 ? `+${row.delta_units}` : row.delta_units}
                              </div>
                            )}
                          </td>
                          <td className="px-3 py-3 text-end font-mono text-xs text-sand-700">
                            {row.lead_time_days}d / {row.net_capacity}u
                          </td>
                          <td className="px-3 py-3 text-end font-mono text-xs text-palm-950">
                            {row.status === "dropped" ? "AED 0.00" : fmtAed(row.line_cost_aed)}
                          </td>
                          <td
                            className="px-4 py-3 text-end"
                            onClick={(e) => e.stopPropagation()}
                          >
                            {row.status === "dropped" ? (
                              <span className="inline-flex items-center px-2 py-1 rounded-md bg-red-100 text-red-800 text-[11px] font-semibold">
                                {isAr ? "متعطل" : "Unavailable"}
                              </span>
                            ) : (
                              <button
                                type="button"
                                disabled={loading}
                                onClick={() => handleMarkUnavailable(row.producer_id)}
                                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-sand-100 hover:bg-red-50 border border-sand-300 hover:border-red-300 text-xs font-medium text-palm-950 hover:text-red-800 transition-colors"
                              >
                                <UserX className="w-3.5 h-3.5" />
                                <span>{isAr ? "غير متاح" : "Mark unavailable"}</span>
                              </button>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              {/* Mobile Stacked Cards (320px–767px: ZERO horizontal scrolling) */}
              <div className="md:hidden divide-y divide-sand-200">
                {diffRows.map((row) => {
                  const isSelected = selectedProducerId === row.producer_id;
                  return (
                    <div
                      key={row.key}
                      onClick={() => setSelectedProducerId(row.producer_id)}
                      className={`p-4 space-y-2 ${
                        row.status !== "unchanged" ? "liwa-row-changed" : ""
                      } ${
                        row.status === "dropped"
                          ? "bg-red-50/70"
                          : isSelected
                          ? "bg-bronze-100/50"
                          : "bg-white"
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div className="min-w-0">
                          <div className="font-semibold text-sm text-palm-950">
                            {row.producer_name}
                          </div>
                          <div className="text-xs text-sand-700">{row.product_name}</div>
                        </div>
                        <div className="text-end font-mono shrink-0">
                          <div className="text-sm font-bold text-palm-950">
                            {row.status === "dropped" ? `0 (was ${row.base_units})` : `${row.rev_units}u`}
                          </div>
                          <div className="text-[11px] text-sand-700">
                            {row.status === "dropped" ? "AED 0.00" : fmtAed(row.line_cost_aed)}
                          </div>
                        </div>
                      </div>
                      <div className="flex items-center justify-between gap-2 pt-1">
                        <span className="text-[11px] font-mono text-sand-700">
                          {row.lead_time_days}d lead • cap {row.net_capacity}u
                        </span>
                        {row.status === "dropped" ? (
                          <span className="px-2 py-0.5 rounded bg-red-100 text-red-800 text-[11px] font-semibold">
                            {isAr ? "متعطل" : "Unavailable"}
                          </span>
                        ) : (
                          <button
                            type="button"
                            disabled={loading}
                            onClick={(e) => {
                              e.stopPropagation();
                              handleMarkUnavailable(row.producer_id);
                            }}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-sand-100 border border-sand-300 text-xs font-medium text-palm-950"
                          >
                            <UserX className="w-3.5 h-3.5" />
                            <span>{isAr ? "غير متاح" : "Mark unavailable"}</span>
                          </button>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Right Column: Selected Producer "My Share" + End-to-End Availability Impact */}
            <div className="lg:col-span-4 space-y-5">
              <div className="rounded-2xl bg-white border border-sand-300 p-5 shadow-sm space-y-4">
                <div className="flex items-center justify-between gap-2">
                  <div className="text-[11px] font-mono uppercase tracking-wider text-bronze-700">
                    {isAr ? "حصتي • عرض المنتج" : "MY SHARE • PRODUCER VIEW"}
                  </div>
                  <Store className="w-4 h-4 text-bronze-600" />
                </div>

                {selectedProducerRows.length > 0 ? (
                  <>
                    <div>
                      <h3 className="font-display text-2xl font-semibold text-palm-950">
                        {selectedProducerRows[0].producer_name}
                      </h3>
                      <p className="text-xs text-sand-700">{selectedProducerRows[0].town}</p>
                    </div>

                    <div className="rounded-xl bg-sand-100 border border-sand-200 p-3.5 space-y-2 text-xs">
                      {selectedProducerRows.map((r) => (
                        <div key={r.key} className="flex items-center justify-between gap-2">
                          <span className="text-palm-950 font-medium">{r.product_name}</span>
                          <span className="font-mono font-bold text-palm-900 shrink-0">
                            {r.rev_units}u • {r.status === "dropped" ? "AED 0.00" : fmtAed(r.line_cost_aed)}
                          </span>
                        </div>
                      ))}
                      <div className="pt-2 border-t border-sand-200 text-[11px] text-sand-700">
                        {isAr
                          ? "قيمة فرصة محاكاة (ليست مبيعات فعلية)."
                          : "Potential synthetic order opportunity (not realized sales)."}
                      </div>
                    </div>

                    {/* End-to-end producer availability toggle (updates real isolated SQLite & recalculates) */}
                    <div className="rounded-xl bg-palm-50 border border-palm-200 p-3.5 space-y-2">
                      <div className="text-xs font-semibold text-palm-950">
                        {isAr
                          ? "جرّب تجربة المنتج: تحديث التوفر"
                          : "Producer end-to-end check: Toggle availability"}
                      </div>
                      <p className="text-[11px] text-palm-900/80 leading-relaxed">
                        {isAr
                          ? "عند إيقاف توفر هذا المنتج في قاعدة البيانات المعزولة، يعيد المحرك حساب الطلب التعاوني فوراً."
                          : "Pause this producer's live availability in your isolated session to see how their change affects the cooperative order."}
                      </p>
                      <button
                        type="button"
                        disabled={togglingProducer || loading}
                        onClick={() =>
                          handleToggleProducerAvailability(selectedProducerRows[0].producer_id)
                        }
                        className="w-full inline-flex items-center justify-center gap-2 px-3 py-2 rounded-lg bg-palm-900 hover:bg-palm-800 text-sand-50 text-xs font-semibold transition-colors disabled:opacity-60"
                      >
                        {pausedProducerId === selectedProducerRows[0].producer_id ? (
                          <>
                            <ToggleLeft className="w-4 h-4 text-amber-300" />
                            <span>{isAr ? "استعادة التوفر للطلبات" : "Restore producer availability"}</span>
                          </>
                        ) : (
                          <>
                            <ToggleRight className="w-4 h-4 text-emerald-300" />
                            <span>{isAr ? "إيقاف التوفر مؤقتاً وإعادة الحساب" : "Pause availability & recalculate"}</span>
                          </>
                        )}
                      </button>
                    </div>
                  </>
                ) : (
                  <p className="text-xs text-sand-700">
                    {isAr
                      ? "اختر منتجاً من الجدول لعرض حصته وتأثير توفره."
                      : "Select any producer from the order sheet to inspect their share."}
                  </p>
                )}
              </div>

              {/* 4. Buyer Takeaway Decision Card */}
              {promiseDecision && (
                <div className="rounded-2xl bg-charcoal-950 text-sand-50 border border-charcoal-800 p-5 space-y-3 shadow-sm">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[10px] font-mono uppercase tracking-wider text-bronze-400">
                      {isAr ? "قرار المشتري الرئيسي" : "BUYER PROMISE DECISION"}
                    </span>
                    <ShieldCheck className="w-4 h-4 text-emerald-400" />
                  </div>
                  <h3 className="font-display text-xl font-semibold text-white leading-snug">
                    {isAr
                      ? "كم وحدة يمكنني التعهد بها إذا تعطل أي مورد واحد؟"
                      : "How many units could I still promise if any one supplier dropped out?"}
                  </h3>
                  <div className="rounded-xl bg-charcoal-900 border border-charcoal-800 p-3.5">
                    <div className="flex items-baseline justify-between gap-2">
                      <span className="font-display text-3xl font-bold text-bronze-400">
                        {promiseDecision.guaranteed_units_any_single_outage} / {promiseDecision.requested_units}
                      </span>
                      <span className="text-xs font-mono text-amber-300">
                        {promiseDecision.quantity_at_risk_units > 0
                          ? isAr
                            ? `${promiseDecision.quantity_at_risk_units} وحدة معرضة للخطر`
                            : `${promiseDecision.quantity_at_risk_units} units at risk`
                          : isAr
                          ? "0 وحدة معرضة للخطر"
                          : "0 units at risk"}
                      </span>
                    </div>
                    {promiseDecision.weakest_case?.removed_producer_name && (
                      <div className="mt-2 pt-2 border-t border-charcoal-800 text-xs text-charcoal-300 space-y-1">
                        <div>
                          <span className="text-charcoal-400">{isAr ? "أضعف حالة:" : "Weakest case:"}</span>{" "}
                          <span className="text-white font-medium">
                            {promiseDecision.weakest_case.removed_producer_name}
                          </span>
                        </div>
                        {promiseDecision.weakest_case.affected_components?.length > 0 && (
                          <div>
                            <span className="text-charcoal-400">
                              {isAr ? "المكون المتأثر:" : "Affected component:"}
                            </span>{" "}
                            <span className="text-amber-300 font-medium">
                              {promiseDecision.weakest_case.affected_components
                                .map((c: any) => `${c.product_name_en} (-${c.shortfall_units})`)
                                .join(", ")}
                            </span>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                  <div className="flex flex-wrap items-center justify-between gap-2 text-[11px] font-mono text-charcoal-400">
                    <span>
                      {promiseDecision.all_outage_validations_passed
                        ? isAr
                          ? "كل حالات التعطل موثّقة بالفلس"
                          : "All outage plans validated (fils)"
                        : "Validation warning"}
                    </span>
                    {promiseDecision.any_lower_bound && (
                      <span className="text-amber-300">
                        {isAr ? "حد أدنى (انتهى وقت الحل)" : "Lower bound (timeout)"}
                      </span>
                    )}
                  </div>
                </div>
              )}
            </div>
          </div>
        </section>
      )}

      {/* 5. Secondary Routes + Verbatim Documented Stakeholder Consultations */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-10 border-t border-sand-200 space-y-10">
        {/* Secondary Routes */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <button
            type="button"
            onClick={() => onNavigate("visitor")}
            className="text-start rounded-xl bg-white border border-sand-200 hover:border-bronze-500 p-4 transition-colors"
          >
            <div className="flex items-center gap-2 text-palm-950 font-semibold text-sm">
              <Compass className="w-4 h-4 text-bronze-600" />
              <span>{isAr ? "اكتشف ليوا وإعادة الطلب" : "Discover Liwa & Repeat Orders"}</span>
            </div>
            <p className="text-xs text-sand-700 mt-1">
              {isAr
                ? "استكشاف المنتجين وجواز ليوا الرقمي للطلبات بعد الموسم."
                : "Visitor QR passport and post-festival repeat purchasing."}
            </p>
          </button>

          <button
            type="button"
            onClick={() => onNavigate("business")}
            className="text-start rounded-xl bg-white border border-sand-200 hover:border-bronze-500 p-4 transition-colors"
          >
            <div className="flex items-center gap-2 text-palm-950 font-semibold text-sm">
              <Store className="w-4 h-4 text-bronze-600" />
              <span>{isAr ? "مساعد الأعمال للمنتجين" : "Producer Business Copilot"}</span>
            </div>
            <p className="text-xs text-sand-700 mt-1">
              {isAr
                ? "إدارة التوفر والمخزون وتوقعات الطلب لـ 14 يوماً."
                : "Manage availability, stock, capacity, and 14-day demand forecasts."}
            </p>
          </button>

          <button
            type="button"
            onClick={() => onNavigate("command")}
            className="text-start rounded-xl bg-white border border-sand-200 hover:border-bronze-500 p-4 transition-colors"
          >
            <div className="flex items-center gap-2 text-palm-950 font-semibold text-sm">
              <Cpu className="w-4 h-4 text-bronze-600" />
              <span>{isAr ? "مركز القيادة والتوأم الرقمي" : "Full Command Center & Digital Twin"}</span>
            </div>
            <p className="text-xs text-sand-700 mt-1">
              {isAr
                ? "محرر السيناريوهات الكامل واختبار N-2 والتوأم الإقليمي."
                : "Full scenario editor, N-2 stress testing, Digital Twin, and benchmarks."}
            </p>
          </button>
        </div>

        {/* Authorised Verbatim Stakeholder Consultations (word-for-word from docs/STAKEHOLDER_ACKNOWLEDGEMENTS.md) */}
        <div>
          <div className="text-[11px] font-mono uppercase tracking-[0.16em] text-bronze-700">
            {isAr
              ? "استشارات مكتوبة موثقة بموافقة خطية على النشر (نص حرفي)"
              : "DOCUMENTED STAKEHOLDER CONSULTATIONS • AUTHORISED VERBATIM QUOTATIONS"}
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mt-3">
            <article className="rounded-2xl bg-white border border-sand-200 p-5 space-y-2.5">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <h3 className="font-display text-xl font-semibold text-palm-950">
                    Ubaid ur Rahman
                  </h3>
                  <p className="text-xs text-sand-700">
                    Agricultural products producer and local market operator (~7 yrs self-reported • Al Dhafra / Liwa)
                  </p>
                </div>
                <span className="px-2 py-0.5 rounded bg-sand-100 border border-sand-200 text-[10px] font-mono text-sand-900">
                  LL-001
                </span>
              </div>
              <div className="flex gap-2 text-xs sm:text-sm text-palm-950 leading-relaxed">
                <Quote className="w-4 h-4 text-bronze-500 shrink-0 mt-0.5" />
                <p>
                  &ldquo;I see potential in this project for local producers and small businesses. A platform that allows producers to display their products, update availability and receive customer orders could improve their visibility and create additional business opportunities.&rdquo;
                </p>
              </div>
            </article>

            <article className="rounded-2xl bg-white border border-sand-200 p-5 space-y-2.5">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <h3 className="font-display text-xl font-semibold text-palm-950">
                    Abdullah bin Khalid
                  </h3>
                  <p className="text-xs text-sand-700">
                    Farmer — agricultural operations, crop management &amp; irrigation (~8 yrs self-reported • Abu Dhabi)
                  </p>
                </div>
                <span className="px-2 py-0.5 rounded bg-sand-100 border border-sand-200 text-[10px] font-mono text-sand-900">
                  LL-002
                </span>
              </div>
              <div className="flex gap-2 text-xs sm:text-sm text-palm-950 leading-relaxed">
                <Quote className="w-4 h-4 text-bronze-500 shrink-0 mt-0.5" />
                <p>
                  &ldquo;I believe LiwaLink Nexus could provide useful opportunities for local farmers and producers by helping them present their products, connect with customers and manage product availability more effectively.&rdquo;
                </p>
              </div>
            </article>
          </div>
          <p className="mt-2.5 text-[11px] text-sand-700">
            Source: <span className="font-mono">docs/STAKEHOLDER_ACKNOWLEDGEMENTS.md</span> — Informal stakeholder consultation with written publication consent (not formal commercial partnerships or signed contracts). All workspace orders use synthetic reference data.
          </p>
        </div>
      </section>
    </div>
  );
}
