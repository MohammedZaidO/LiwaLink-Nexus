"use client";

import React, { useEffect, useState } from "react";
import dynamic from "next/dynamic";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import {
  Cpu,
  AlertOctagon,
  CheckCircle2,
  XCircle,
  Scale,
  Globe,
  FlaskConical,
  BarChart3,
  ShieldCheck,
  Clock,
} from "lucide-react";
import { api } from "@/lib/api";
import { useLang } from "@/lib/i18n";
import { OpportunityCompilerPanel } from "./OpportunityCompilerPanel";

const DigitalTwinMap = dynamic(
  () => import("./DigitalTwinMap").then((m) => m.DigitalTwinMap),
  { ssr: false }
);

type SubTab = "optimizer" | "compiler" | "twin" | "impact" | "research";

export function CommandCenter() {
  const { lang, t } = useLang();
  const [subTab, setSubTab] = useState<SubTab>("compiler");

  // Optimizer state (Scenario B Core)
  const [quantity, setQuantity] = useState(200);
  const [deadline, setDeadline] = useState(5);
  const [budget, setBudget] = useState(8500);
  const [wCost, setWCost] = useState(0.35);
  const [wResilience, setWResilience] = useState(0.30);
  const [wFairness, setWFairness] = useState(0.35);
  const [prioritizeSmall, setPrioritizeSmall] = useState(true);
  const [optResult, setOptResult] = useState<any | null>(null);
  const [activeOrder, setActiveOrder] = useState<any | null>(null);
  const [disruption, setDisruption] = useState<any | null>(null);
  const [selectedDisruptProducer, setSelectedDisruptProducer] = useState<string>("");
  const [busy, setBusy] = useState(false);
  const [banner, setBanner] = useState<string | null>(null);
  const [ackException, setAckException] = useState(false);
  const [lastOptSignature, setLastOptSignature] = useState<string | null>(null);

  const currentSignature = JSON.stringify({
    quantity,
    deadline,
    budget,
    wCost,
    wResilience,
    wFairness,
    prioritizeSmall,
  });
  const isPreviewStale = !optResult || lastOptSignature !== currentSignature;
  const isOverBudget = !isPreviewStale && optResult?.budget?.status === "over_budget";
  const isPartial = !isPreviewStale && (optResult?.summary?.unmet_units ?? 0) > 0;
  const isInfeasible = !isPreviewStale && Boolean(optResult && optResult.summary.fulfilled_units === 0);
  const requiresAck = !isPreviewStale && Boolean(optResult && (isOverBudget || isPartial) && !isInfeasible);

  useEffect(() => {
    setAckException(false);
  }, [currentSignature]);

  // Twin, Impact, Research state
  const [twinData, setTwinData] = useState<any | null>(null);
  const [impactData, setImpactData] = useState<any | null>(null);
  const [researchData, setResearchData] = useState<any | null>(null);

  async function runOptimization() {
    const sig = currentSignature;
    setBusy(true);
    setAckException(false);
    try {
      const res = await api.optimize({
        items: [{ product_id: "prod-sku-date-box", quantity }],
        deadline_days: deadline,
        budget_aed: budget,
        cost_weight: wCost,
        resilience_weight: wResilience,
        fairness_weight: wFairness,
        prioritize_small_liwa: prioritizeSmall,
      });
      setOptResult(res);
      setLastOptSignature(sig);
    } finally {
      setBusy(false);
    }
  }

  async function submitConfirmedOrder() {
    if (isPreviewStale) {
      setBanner(
        lang === "ar"
          ? "تغيّرت المعاملات — يرجى إعادة تشغيل المُحسِّن قبل تأكيد الطلب."
          : "Order parameters changed — re-run the optimizer before confirming the order."
      );
      return;
    }
    if (isInfeasible) {
      setBanner(
        lang === "ar"
          ? "لا يمكن تأكيد طلب غير قابل للتلبية (0 وحدة متاحة ضمن الموعد النهائي)."
          : "Cannot confirm an infeasible order (0 units fulfillable within the selected deadline)."
      );
      return;
    }
    if (requiresAck && !ackException) {
      setBanner(
        lang === "ar"
          ? "يرجى تأكيد الموافقة الصريحة على تجاوز الميزانية أو التلبية الجزئية قبل اعتماد الطلب."
          : "Explicit acknowledgment is required before confirming an over-budget or partially fulfilled allocation."
      );
      return;
    }
    setBusy(true);
    try {
      const ord = await api.createOrder({
        order_type: "cooperative_commercial",
        buyer_name: "Al Dhafra Hospitality Hotel (Simulated)",
        buyer_segment: "hotel",
        items: [{ product_id: "prod-sku-date-box", quantity }],
        deadline_days: deadline,
        budget_aed: budget,
        cost_weight: wCost,
        resilience_weight: wResilience,
        fairness_weight: wFairness,
        prioritize_small_liwa: prioritizeSmall,
        auto_confirm: true,
      });
      setActiveOrder(ord);
      setDisruption(null);
      if (ord.allocations?.length > 0) {
        setSelectedDisruptProducer(ord.allocations[0].producer_id);
      }
      setBanner(
        lang === "ar"
          ? `تم تأكيد الطلب التعاوني (${ord.id}). يمكنك الآن محاكاة تعثر أحد المنتجين.`
          : `Confirmed simulated cooperative order ${ord.id} (${ord.fulfilled_units}/${ord.requested_units} boxes). You can now simulate a supplier disruption below.`
      );
      refreshSecondary();
    } catch (err: any) {
      setBanner(
        lang === "ar"
          ? `تعذر تأكيد الطلب التعاوني: ${err?.message || "لا توجد طاقة متاحة ضمن الموعد النهائي المحدد."}`
          : `Could not confirm cooperative order: ${err?.message || "No available producer capacity meets the selected deadline."}`
      );
    } finally {
      setBusy(false);
    }
  }

  async function handleSimulateDisruption() {
    if (!activeOrder || !selectedDisruptProducer) return;
    setBusy(true);
    try {
      const res = await api.triggerDisruption(activeOrder.id, {
        unavailable_producer_id: selectedDisruptProducer,
        reason: "Simulated harvest / cold-chain disruption in Al Dhafra",
      });
      setDisruption(res);
      setBanner(lang === "ar" ? res.summary_ar : res.summary_en);
    } catch (err: any) {
      setBanner(`Error: ${err.message}`);
    } finally {
      setBusy(false);
    }
  }

  async function handleApproveDisruption(approved: boolean) {
    if (!disruption) return;
    setBusy(true);
    try {
      const res = await api.approveDisruption(disruption.disruption_id, approved);
      const refreshedOrder = await api.getOrder(activeOrder.id);
      setActiveOrder(refreshedOrder);
      setDisruption({ ...disruption, approval_status: res.approval_status });
      setBanner(
        approved
          ? lang === "ar"
            ? `تم اعتماد الخطة المعدلة وتحديث الطلب (${activeOrder.id}) مع حفظ سجل التدقيق.`
            : `Revised cooperative plan APPROVED for ${activeOrder.id} (Plan v${res.new_plan_version}) and recorded in audit trail.`
          : `Revised plan rejected; order marked disrupted.`
      );
      refreshSecondary();
    } finally {
      setBusy(false);
    }
  }

  async function refreshSecondary() {
    const [tw, imp, res] = await Promise.all([
      api.digitalTwin(),
      api.impact(),
      api.researchValidation(),
    ]);
    setTwinData(tw);
    setImpactData(imp);
    setResearchData(res);
  }

  useEffect(() => {
    runOptimization();
    refreshSecondary();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const baselineChartData = optResult
    ? [
        {
          name: "MILP Coop",
          cost: optResult.summary.total_cost_aed,
          smallProducers: optResult.summary.small_producers_count,
          hhiPct: Math.round(optResult.summary.hhi_concentration * 100),
        },
        ...optResult.baselines.map((b: any) => ({
          name:
            b.strategy === "lowest_price_first"
              ? "Lowest-Price"
              : b.strategy === "equal_allocation"
              ? "Equal Split"
              : "Single-Vendor",
          cost: b.summary.total_cost_aed,
          smallProducers: b.summary.small_producers_count,
          hhiPct: Math.round(b.summary.hhi_concentration * 100),
        })),
      ]
    : [];

  return (
    <div className="min-h-screen bg-charcoal-950 text-sand-100">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-6 sm:py-8 space-y-6">
        {/* Header & Sub-tabs */}
        <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-4 border-b border-charcoal-800 pb-5">
          <div>
            <div className="text-xs font-mono uppercase tracking-widest text-bronze-400">
              Al Dhafra Economic Intelligence
            </div>
            <h1 className="font-display text-3xl sm:text-4xl font-semibold text-white mt-1">
              {t("cmdTitle")}
            </h1>
            <p className="text-xs sm:text-sm text-charcoal-300 mt-1 max-w-2xl">
              {t("cmdSub")}
            </p>
          </div>

          <div className="flex flex-wrap gap-1.5 bg-charcoal-900 p-1 rounded-xl border border-charcoal-800">
            {[
              {
                id: "compiler" as SubTab,
                label: lang === "ar" ? "مُترجم الفرص والمرونة" : "Opportunity Compiler",
                icon: <ShieldCheck className="w-3.5 h-3.5" />,
              },
              { id: "optimizer" as SubTab, label: t("tabOptimizer"), icon: <Cpu className="w-3.5 h-3.5" /> },
              { id: "twin" as SubTab, label: t("tabTwin"), icon: <Globe className="w-3.5 h-3.5" /> },
              { id: "impact" as SubTab, label: t("tabImpact"), icon: <BarChart3 className="w-3.5 h-3.5" /> },
              { id: "research" as SubTab, label: t("tabResearch"), icon: <FlaskConical className="w-3.5 h-3.5" /> },
            ].map((tb) => (
              <button
                key={tb.id}
                type="button"
                onClick={() => setSubTab(tb.id)}
                className={`flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                  subTab === tb.id
                    ? "bg-bronze-600 text-white"
                    : "text-charcoal-300 hover:text-white hover:bg-charcoal-800"
                }`}
              >
                {tb.icon}
                <span>{tb.label}</span>
              </button>
            ))}
          </div>
        </div>

        {banner && (
          <div className="p-4 rounded-xl bg-palm-950 border border-palm-600/60 text-sand-100 text-sm flex items-start justify-between gap-3">
            <span className="leading-relaxed">{banner}</span>
            <button type="button" onClick={() => setBanner(null)} className="text-xs text-bronze-400 shrink-0">
              ✕
            </button>
          </div>
        )}

        {/* ==================== TAB 1: OPTIMIZER & DISRUPTION RECOVERY ==================== */}
        {subTab === "optimizer" && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
              {/* Controls */}
              <div className="lg:col-span-4 bg-charcoal-900 border border-charcoal-800 rounded-2xl p-5 space-y-4">
                <div className="flex items-center justify-between">
                  <h2 className="font-display text-xl font-semibold text-white">
                    {lang === "ar" ? "معاملات الطلب التعاوني" : "Cooperative Order Parameters"}
                  </h2>
                  <span className="text-[11px] font-mono text-bronze-400">OR-Tools CBC</span>
                </div>

                <div className="space-y-3 text-xs">
                  <div>
                    <label className="text-charcoal-300 block mb-1">
                      {lang === "ar" ? "صناديق هدايا التمور الإماراتية الفاخرة (وحدة)" : "Premium Emirati Date Gift Boxes (Units)"}
                    </label>
                    <input
                      type="number"
                      min={10}
                      max={1000}
                      value={quantity}
                      onChange={(e) => setQuantity(Number(e.target.value))}
                      className="w-full px-3 py-2 rounded-lg bg-charcoal-950 border border-charcoal-700 font-mono text-white"
                    />
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="text-charcoal-300 block mb-1">
                        {lang === "ar" ? "الموعد النهائي (أيام)" : "Deadline (days)"}
                      </label>
                      <input
                        type="number"
                        min={1}
                        max={20}
                        value={deadline}
                        onChange={(e) => setDeadline(Number(e.target.value))}
                        className="w-full px-3 py-2 rounded-lg bg-charcoal-950 border border-charcoal-700 font-mono text-white"
                      />
                    </div>
                    <div>
                      <label className="text-charcoal-300 block mb-1">
                        {lang === "ar" ? "الميزانية المستهدفة (درهم)" : "Target Budget (AED)"}
                      </label>
                      <input
                        type="number"
                        min={500}
                        step={100}
                        value={budget}
                        onChange={(e) => setBudget(Number(e.target.value))}
                        className="w-full px-3 py-2 rounded-lg bg-charcoal-950 border border-charcoal-700 font-mono text-white"
                      />
                    </div>
                  </div>

                  {/* Multi-objective weight sliders */}
                  <div className="pt-2 border-t border-charcoal-800 space-y-2.5">
                    <div className="text-[11px] font-semibold uppercase tracking-wider text-bronze-400 flex items-center gap-1.5">
                      <Scale className="w-3.5 h-3.5" />
                      {lang === "ar" ? "أوزان الأهداف المتعددة" : "Multi-Objective Weights"}
                    </div>
                    <div>
                      <div className="flex justify-between">
                        <span>{lang === "ar" ? "تقليل التكلفة" : "Cost Minimization"}</span>
                        <span className="font-mono">{Math.round(wCost * 100)}%</span>
                      </div>
                      <input
                        type="range"
                        min={0.05}
                        max={0.9}
                        step={0.05}
                        value={wCost}
                        onChange={(e) => setWCost(Number(e.target.value))}
                        className="w-full accent-bronze-500"
                      />
                    </div>
                    <div>
                      <div className="flex justify-between">
                        <span>{lang === "ar" ? "مرونة سلسلة التوريد" : "Supply Resilience"}</span>
                        <span className="font-mono">{Math.round(wResilience * 100)}%</span>
                      </div>
                      <input
                        type="range"
                        min={0.05}
                        max={0.9}
                        step={0.05}
                        value={wResilience}
                        onChange={(e) => setWResilience(Number(e.target.value))}
                        className="w-full accent-bronze-500"
                      />
                    </div>
                    <div>
                      <div className="flex justify-between">
                        <span>{lang === "ar" ? "عدالة المنتجين المحليين" : "Local Producer Fairness"}</span>
                        <span className="font-mono">{Math.round(wFairness * 100)}%</span>
                      </div>
                      <input
                        type="range"
                        min={0.05}
                        max={0.9}
                        step={0.05}
                        value={wFairness}
                        onChange={(e) => setWFairness(Number(e.target.value))}
                        className="w-full accent-bronze-500"
                      />
                    </div>
                    <label className="flex items-center gap-2 pt-1 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={prioritizeSmall}
                        onChange={(e) => setPrioritizeSmall(e.target.checked)}
                        className="accent-bronze-500"
                      />
                      <span>{lang === "ar" ? "إعطاء الأولوية للمنتجين العائليين الصغار في ليوا" : "Prioritize small Liwa family producers"}</span>
                    </label>
                  </div>
                </div>

                <div className="space-y-2 pt-2">
                  <button
                    type="button"
                    disabled={busy}
                    onClick={runOptimization}
                    className="w-full py-2.5 rounded-xl bg-bronze-600 hover:bg-bronze-500 text-white text-xs font-semibold transition-colors"
                  >
                    {t("runOptimizer")}
                  </button>

                  {optResult && isPreviewStale && (
                    <div
                      role="status"
                      className="p-2.5 rounded-lg bg-charcoal-950 border border-bronze-500/40 text-[11px] text-bronze-300"
                    >
                      {lang === "ar"
                        ? "تغيّرت المعاملات — أعد تشغيل المُحسِّن لتحديث المعاينة قبل التأكيد."
                        : "Parameters changed — re-run the optimizer to refresh the preview before confirming."}
                    </div>
                  )}

                  {isInfeasible && (
                    <div
                      role="alert"
                      className="p-2.5 rounded-lg bg-red-950/60 border border-red-500/50 text-[11px] text-red-200"
                    >
                      {lang === "ar"
                        ? "التخصيص غير قابل للتنفيذ (0 وحدة متاحة). قم بزيادة الموعد النهائي أو تعديل الكمية."
                        : "Allocation is infeasible (0 units fulfillable). Increase the deadline or adjust quantity."}
                    </div>
                  )}

                  {requiresAck && (
                    <label className="flex items-start gap-2 p-2.5 rounded-lg bg-amber-950/50 border border-amber-500/50 text-[11px] text-amber-200 cursor-pointer">
                      <input
                        type="checkbox"
                        checked={ackException}
                        onChange={(e) => setAckException(e.target.checked)}
                        className="mt-0.5 accent-amber-500 shrink-0"
                      />
                      <span>
                        {lang === "ar"
                          ? `أُقرّ صراحةً بالمضي قدمًا في هذا التخصيص المُحاكى رغم ${
                              isOverBudget && isPartial
                                ? `تجاوز الميزانية (${Math.abs(optResult.budget.variance_aed).toLocaleString()} درهم) والتلبية الجزئية (${optResult.summary.unmet_units} وحدة غير ملباة)`
                                : isOverBudget
                                ? `تجاوز الميزانية بمقدار ${Math.abs(optResult.budget.variance_aed).toLocaleString()} درهم`
                                : `التلبية الجزئية (${optResult.summary.unmet_units} وحدة غير ملباة)`
                            }.`
                          : `I explicitly acknowledge proceeding with this simulated allocation despite ${
                              isOverBudget && isPartial
                                ? `being AED ${Math.abs(optResult.budget.variance_aed).toLocaleString()} over budget and ${optResult.summary.unmet_units} unmet unit(s)`
                                : isOverBudget
                                ? `being AED ${Math.abs(optResult.budget.variance_aed).toLocaleString()} over target budget`
                                : `${optResult.summary.unmet_units} unmet unit(s)`
                            }.`}
                      </span>
                    </label>
                  )}

                  <button
                    type="button"
                    disabled={busy || isPreviewStale || isInfeasible || (requiresAck && !ackException)}
                    onClick={submitConfirmedOrder}
                    className="w-full py-2.5 rounded-xl bg-palm-700 hover:bg-palm-600 disabled:opacity-45 disabled:cursor-not-allowed text-white text-xs font-semibold transition-colors"
                  >
                    {t("submitConfirmOrder")}
                  </button>
                </div>
              </div>

              {/* Solver Telemetry + Allocations + Baselines */}
              <div className="lg:col-span-8 space-y-4">
                {optResult && (
                  <>
                    {/* Solver Telemetry Strip */}
                    <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
                      {[
                        {
                          label: lang === "ar" ? "حالة المُحسِّن" : "Solver Status",
                          val: `${optResult.solver.status} (${optResult.solver.runtime_ms}ms)`,
                          warn: false,
                        },
                        {
                          label: lang === "ar" ? "التلبية" : "Fulfilment",
                          val: `${optResult.summary.fulfilled_units}/${optResult.summary.requested_units}`,
                          warn: optResult.summary.unmet_units > 0,
                        },
                        {
                          label: lang === "ar" ? "التكلفة التقديرية" : "Est. Total Cost",
                          val: `AED ${optResult.summary.total_cost_aed.toLocaleString()}`,
                          warn: optResult.budget?.status === "over_budget",
                        },
                        {
                          label: lang === "ar" ? "المنتجون الصغار" : "Small Producers",
                          val: `${optResult.summary.small_producers_count} (${Math.round(optResult.summary.small_producer_unit_share * 100)}%)`,
                          warn: false,
                        },
                        {
                          label: lang === "ar" ? "التركّز / المخالفات" : "HHI / Violations",
                          val: `${optResult.summary.hhi_concentration} / ${optResult.solver.constraint_violations_count}`,
                          warn: optResult.solver.constraint_violations_count > 0,
                        },
                      ].map((k, i) => (
                        <div
                          key={i}
                          className={`rounded-xl p-3 border ${
                            k.warn
                              ? "bg-amber-950/50 border-amber-500/60"
                              : "bg-charcoal-900 border-charcoal-800"
                          }`}
                        >
                          <div className="text-[10px] text-charcoal-400 uppercase">{k.label}</div>
                          <div className={`font-mono text-sm font-semibold mt-1 ${k.warn ? "text-amber-300" : "text-white"}`}>
                            {k.val}
                          </div>
                        </div>
                      ))}
                    </div>

                    {/* Explicit Budget Variance Banner */}
                    {optResult.budget?.status === "over_budget" && (
                      <div
                        role="alert"
                        className="p-3.5 rounded-xl bg-amber-950/60 border border-amber-500/60 text-xs text-amber-200 flex flex-wrap items-center justify-between gap-2"
                      >
                        <div className="flex items-center gap-2 font-medium">
                          <AlertOctagon className="w-4 h-4 text-amber-400 shrink-0" />
                          <span>
                            {lang === "ar"
                              ? `تجاوز الميزانية المستهدفة بمقدار ${Math.abs(optResult.budget.variance_aed).toLocaleString()} درهم (التكلفة الإجمالية ${optResult.summary.total_cost_aed.toLocaleString()} درهم مقابل ميزانية ${optResult.budget.budget_aed.toLocaleString()} درهم شاملاً اللوجستيات).`
                              : `Over target budget by AED ${Math.abs(optResult.budget.variance_aed).toLocaleString()} (est. total AED ${optResult.summary.total_cost_aed.toLocaleString()} incl. logistics vs AED ${optResult.budget.budget_aed.toLocaleString()} target budget).`}
                          </span>
                        </div>
                        <span className="font-mono text-[10px] uppercase px-2 py-0.5 rounded bg-amber-500/20 text-amber-300 border border-amber-500/40">
                          {lang === "ar" ? "تجاوز الميزانية" : "OVER BUDGET"}
                        </span>
                      </div>
                    )}

                    {/* Explanation */}
                    <div className="p-4 rounded-xl bg-charcoal-900 border border-charcoal-800 text-xs text-sand-200 leading-relaxed">
                      {lang === "ar" ? optResult.explanation_ar : optResult.explanation_en}
                    </div>

                    {/* Allocation Table */}
                    <div className="bg-charcoal-900 border border-charcoal-800 rounded-2xl p-4 overflow-x-auto">
                      <h3 className="text-xs font-semibold uppercase tracking-wider text-bronze-400 mb-3">
                        {lang === "ar" ? "تخصيص المنتجين الأمثل (MILP)" : "MILP Optimal Producer Allocation"}
                      </h3>
                      <table className="w-full text-xs text-start">
                        <thead>
                          <tr className="border-b border-charcoal-800 text-charcoal-400">
                            <th className="py-2 text-start">{lang === "ar" ? "المنتج" : "Producer"}</th>
                            <th className="py-2 text-start">{lang === "ar" ? "المدينة" : "Town"}</th>
                            <th className="py-2 text-end">{lang === "ar" ? "الوحدات" : "Units"}</th>
                            <th className="py-2 text-end">{lang === "ar" ? "سعر الوحدة" : "Unit Price"}</th>
                            <th className="py-2 text-end">{lang === "ar" ? "المسافة التقديرية*" : "Est. Dist*"}</th>
                            <th className="py-2 text-end">{lang === "ar" ? "المشتريات" : "Procurement"}</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-charcoal-800/70 font-mono">
                          {optResult.allocations.map((a: any) => (
                            <tr key={a.producer_id}>
                              <td className="py-2 font-sans font-medium text-white">
                                {lang === "ar" ? a.producer_name_ar : a.producer_name_en}
                                {a.is_small_producer && (
                                  <span className="ms-2 px-1.5 py-0.5 rounded bg-palm-900 text-palm-100 text-[10px]">
                                    {lang === "ar" ? "محلي صغير" : "Small Local"}
                                  </span>
                                )}
                              </td>
                              <td className="py-2 font-sans text-charcoal-300">
                                {lang === "ar" ? a.town_ar : a.town_en}
                              </td>
                              <td className="py-2 text-end text-bronze-400 font-semibold">
                                {a.allocated_units} / {a.effective_capacity}
                              </td>
                              <td className="py-2 text-end">AED {a.unit_price_aed.toFixed(2)}</td>
                              <td className="py-2 text-end">{a.estimated_distance_km} km</td>
                              <td className="py-2 text-end text-white">AED {a.procurement_cost_aed.toLocaleString()}</td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                      <p className="text-[10px] text-charcoal-400 mt-2">
                        {lang === "ar"
                          ? "*مسافة خط مستقيم تقديرية (هافرساين)، وليست مسار قيادة فعلي على الطرق."
                          : "*Estimated straight-line (Haversine) distance, not actual road driving route."}
                      </p>
                    </div>

                    {/* Baseline Comparison Chart + Table */}
                    <div className="bg-charcoal-900 border border-charcoal-800 rounded-2xl p-4 grid grid-cols-1 md:grid-cols-2 gap-4 items-center">
                      <div>
                        <h3 className="text-xs font-semibold uppercase tracking-wider text-bronze-400 mb-2">
                          {lang === "ar" ? "مقارنة MILP مع الخطوط المرجعية البسيطة" : "MILP vs Simple Baselines"}
                        </h3>
                        <table className="w-full text-[11px] font-mono">
                          <thead>
                            <tr className="border-b border-charcoal-800 text-charcoal-400">
                              <th className="py-1.5 text-start">{lang === "ar" ? "الاستراتيجية" : "Strategy"}</th>
                              <th className="py-1.5 text-end">{lang === "ar" ? "الملبّى" : "Fulfilled"}</th>
                              <th className="py-1.5 text-end">{lang === "ar" ? "التكلفة (درهم)" : "Cost (AED)"}</th>
                              <th className="py-1.5 text-end">{lang === "ar" ? "الصغار" : "Small"}</th>
                              <th className="py-1.5 text-end">HHI</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-charcoal-800/60">
                            <tr className="text-palm-400 font-semibold">
                              <td className="py-1.5">{lang === "ar" ? "مُحسِّن OR-Tools MILP" : "OR-Tools MILP"}</td>
                              <td className="py-1.5 text-end">{optResult.summary.fulfilled_units}</td>
                              <td className="py-1.5 text-end">{optResult.summary.total_cost_aed}</td>
                              <td className="py-1.5 text-end">{optResult.summary.small_producers_count}</td>
                              <td className="py-1.5 text-end">{optResult.summary.hhi_concentration}</td>
                            </tr>
                            {optResult.baselines.map((b: any) => (
                              <tr key={b.strategy} className="text-charcoal-300">
                                <td className="py-1.5">
                                  {lang === "ar"
                                    ? b.strategy === "lowest_price_first"
                                      ? "الأقل سعراً أولاً"
                                      : b.strategy === "equal_allocation"
                                      ? "توزيع متساوٍ"
                                      : b.strategy === "single_supplier"
                                      ? "مورد واحد"
                                      : b.strategy.replace(/_/g, " ")
                                    : b.strategy.replace(/_/g, " ")}
                                </td>
                                <td className="py-1.5 text-end">{b.summary.fulfilled_units}</td>
                                <td className="py-1.5 text-end">{b.summary.total_cost_aed}</td>
                                <td className="py-1.5 text-end">{b.summary.small_producers_count}</td>
                                <td className="py-1.5 text-end">{b.summary.hhi_concentration}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                      <div className="h-44">
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={baselineChartData}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#232C29" />
                            <XAxis dataKey="name" tick={{ fontSize: 10, fill: "#A8B7B1" }} />
                            <YAxis tick={{ fontSize: 10, fill: "#A8B7B1" }} />
                            <Tooltip contentStyle={{ backgroundColor: "#151A19", borderColor: "#323E3A" }} />
                            <Bar dataKey="hhiPct" name="Concentration HHI (%)" fill="#B48349" radius={[4, 4, 0, 0]} />
                            <Bar dataKey="smallProducers" name="Small Producers (#)" fill="#3D9175" radius={[4, 4, 0, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  </>
                )}
              </div>
            </div>

            {/* Autonomous Disruption Recovery Studio */}
            <section className="bg-charcoal-900 border border-bronze-600/40 rounded-2xl p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h2 className="font-display text-2xl font-semibold text-white flex items-center gap-2">
                    <AlertOctagon className="w-5 h-5 text-amber-400" />
                    {lang === "ar" ? "التعافي الذاتي من تعثر الموردين (مع سجل التدقيق والموافقة)" : "Autonomous Disruption Recovery & Audit Trail"}
                  </h2>
                  <p className="text-xs text-charcoal-300 mt-0.5">
                    {lang === "ar"
                      ? "يحافظ على التخصيصات المؤكدة غير المتأثرة، ويعيد تحسين الطلب المتبقي عبر OR-Tools CBC MILP، ويتطلب موافقة بشرية صريحة."
                      : "Preserves unaffected confirmed allocations, re-optimizes remaining demand via OR-Tools CBC MILP, and requires explicit human approval."}
                  </p>
                </div>

                {activeOrder ? (
                  <div className="flex flex-wrap items-center gap-2">
                    <select
                      aria-label={lang === "ar" ? "اختر المورد لمحاكاة التعثر" : "Select producer to disrupt"}
                      value={selectedDisruptProducer}
                      onChange={(e) => setSelectedDisruptProducer(e.target.value)}
                      className="px-3 py-2 rounded-lg bg-charcoal-950 border border-charcoal-700 text-xs text-white"
                    >
                      {activeOrder.allocations?.map((a: any) => (
                        <option key={a.producer_id} value={a.producer_id}>
                          {lang === "ar" ? a.producer_name_ar : a.producer_name_en} ({a.allocated_units}{" "}
                          {lang === "ar" ? "صندوق" : "boxes"})
                        </option>
                      ))}
                    </select>
                    <button
                      type="button"
                      disabled={busy}
                      onClick={handleSimulateDisruption}
                      className="px-4 py-2 rounded-lg bg-amber-600 hover:bg-amber-500 text-white text-xs font-semibold"
                    >
                      {t("simulateDisruption")}
                    </button>
                  </div>
                ) : (
                  <span className="text-xs font-mono text-bronze-400">
                    {lang === "ar"
                      ? `اضغط «${t("submitConfirmOrder")}» أعلاه لتفعيل التعافي من التعثر.`
                      : `Click "${t("submitConfirmOrder")}" above to activate disruption recovery.`}
                  </span>
                )}
              </div>

              {disruption && (
                <div className="space-y-4 pt-3 border-t border-charcoal-800">
                  <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 font-mono text-xs">
                    <div className="p-3 rounded-xl bg-charcoal-950 border border-charcoal-800">
                      <div className="text-[10px] text-charcoal-400">
                        {lang === "ar" ? "الوحدات المتأثرة" : "Affected Units"}
                      </div>
                      <div className="text-amber-400 text-base font-semibold mt-0.5">{disruption.affected_units}</div>
                    </div>
                    <div className="p-3 rounded-xl bg-charcoal-950 border border-charcoal-800">
                      <div className="text-[10px] text-charcoal-400">
                        {lang === "ar" ? "التلبية المعدّلة" : "Revised Fulfilment"}
                      </div>
                      <div className="text-white text-base font-semibold mt-0.5">
                        {disruption.revised_summary.fulfilled_units}/{disruption.revised_summary.requested_units}
                      </div>
                    </div>
                    <div className="p-3 rounded-xl bg-charcoal-950 border border-charcoal-800">
                      <div className="text-[10px] text-charcoal-400">
                        {lang === "ar" ? "فارق التكلفة" : "Cost Delta"}
                      </div>
                      <div className="text-bronze-400 text-base font-semibold mt-0.5">
                        {disruption.deltas.cost_delta_aed >= 0 ? "+" : ""}AED {disruption.deltas.cost_delta_aed}
                      </div>
                    </div>
                    <div className="p-3 rounded-xl bg-charcoal-950 border border-charcoal-800">
                      <div className="text-[10px] text-charcoal-400">
                        {lang === "ar" ? "مشاركة المنتجين (الصغار)" : "Producer Participation"}
                      </div>
                      <div className="text-white text-sm font-semibold mt-0.5">
                        {disruption.original_summary.participating_producers}→{disruption.revised_summary.participating_producers}{" "}
                        <span className="text-charcoal-400 text-[11px]">
                          ({lang === "ar" ? "صغار" : "small"}: {disruption.original_summary.small_producers_count}→{disruption.revised_summary.small_producers_count}
                          {disruption.deltas.small_producers_delta !== 0
                            ? `, ${disruption.deltas.small_producers_delta > 0 ? "+" : ""}${disruption.deltas.small_producers_delta}`
                            : ""})
                        </span>
                      </div>
                    </div>
                    <div className="p-3 rounded-xl bg-charcoal-950 border border-charcoal-800">
                      <div className="text-[10px] text-charcoal-400">
                        {lang === "ar" ? "حالة الموافقة" : "Approval Status"}
                      </div>
                      <div className="text-palm-400 text-sm font-semibold mt-0.5 uppercase">
                        {lang === "ar"
                          ? disruption.approval_status === "approved"
                            ? "تمت الموافقة"
                            : disruption.approval_status === "rejected"
                            ? "مرفوض"
                            : "بانتظار الموافقة"
                          : disruption.approval_status}
                      </div>
                    </div>
                  </div>

                  {/* Allocation Diff Table */}
                  <div className="overflow-x-auto">
                    <table className="w-full text-xs font-mono">
                      <thead>
                        <tr className="border-b border-charcoal-800 text-charcoal-400">
                          <th className="py-1.5 text-start">{lang === "ar" ? "المنتج" : "Producer"}</th>
                          <th className="py-1.5 text-end">{lang === "ar" ? "الأصلي" : "Original"}</th>
                          <th className="py-1.5 text-end">{lang === "ar" ? "المعدّل" : "Revised"}</th>
                          <th className="py-1.5 text-end">{lang === "ar" ? "الفارق" : "Delta"}</th>
                          <th className="py-1.5 text-end">{lang === "ar" ? "الإجراء" : "Action"}</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-charcoal-800/60">
                        {disruption.allocation_changes.map((ch: any) => (
                          <tr key={ch.producer_id}>
                            <td className="py-1.5 font-sans text-white">
                              {lang === "ar" ? ch.producer_name_ar : ch.producer_name_en}
                            </td>
                            <td className="py-1.5 text-end">{ch.original_units}</td>
                            <td className="py-1.5 text-end">{ch.revised_units}</td>
                            <td
                              className={`py-1.5 text-end font-semibold ${
                                ch.delta_units > 0
                                  ? "text-palm-400"
                                  : ch.delta_units < 0
                                  ? "text-red-400"
                                  : "text-charcoal-400"
                              }`}
                            >
                              {ch.delta_units > 0 ? `+${ch.delta_units}` : ch.delta_units}
                            </td>
                            <td className="py-1.5 text-end uppercase text-[10px] text-bronze-400">
                              {ch.change_type.replace(/_/g, " ")}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  {/* Explicit Human Approval Buttons */}
                  {disruption.approval_status === "pending_approval" && (
                    <div className="flex flex-wrap items-center gap-3 pt-2">
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => handleApproveDisruption(true)}
                        className="px-4 py-2 rounded-xl bg-palm-600 hover:bg-palm-500 text-white text-xs font-semibold inline-flex items-center gap-1.5"
                      >
                        <CheckCircle2 className="w-4 h-4" />
                        {t("approveRevised")}
                      </button>
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => handleApproveDisruption(false)}
                        className="px-4 py-2 rounded-xl bg-charcoal-800 hover:bg-red-900/60 border border-charcoal-700 text-sand-200 text-xs font-semibold inline-flex items-center gap-1.5"
                      >
                        <XCircle className="w-4 h-4" />
                        {t("rejectRevised")}
                      </button>
                    </div>
                  )}
                </div>
              )}

              {/* Audit Trail */}
              {activeOrder?.audit_trail?.length > 0 && (
                <div className="pt-3 border-t border-charcoal-800">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-charcoal-400 mb-2 flex items-center gap-1.5">
                    <Clock className="w-3.5 h-3.5" /> Immutable Order & Disruption Audit Trail
                  </div>
                  <div className="space-y-1 font-mono text-[11px] text-charcoal-300">
                    {activeOrder.audit_trail.slice(0, 5).map((ev: any) => (
                      <div key={ev.id} className="flex items-center justify-between py-1 px-2.5 rounded bg-charcoal-950">
                        <span>
                          [{ev.actor_role}] <strong className="text-bronze-400">{ev.action}</strong> ({ev.entity_id})
                        </span>
                        <span className="text-charcoal-400">{ev.created_at}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </section>
          </div>
        )}

        {/* ==================== TAB 2: REGIONAL ECONOMIC DIGITAL TWIN ==================== */}
        {subTab === "compiler" && <OpportunityCompilerPanel />}

        {subTab === "twin" && twinData && (
          <div className="space-y-5">
            <DigitalTwinMap data={twinData} />
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
              <div className="bg-charcoal-900 border border-charcoal-800 rounded-xl p-4">
                <div className="text-bronze-400 font-semibold">Geographic Provenance</div>
                <p className="text-charcoal-300 mt-1">{twinData.provenance.settlements}</p>
              </div>
              <div className="bg-charcoal-900 border border-charcoal-800 rounded-xl p-4">
                <div className="text-bronze-400 font-semibold">Producer Data Provenance</div>
                <p className="text-charcoal-300 mt-1">{twinData.provenance.producers}</p>
              </div>
              <div className="bg-charcoal-900 border border-charcoal-800 rounded-xl p-4">
                <div className="text-bronze-400 font-semibold">Distance Estimation</div>
                <p className="text-charcoal-300 mt-1">{twinData.provenance.distances}</p>
              </div>
            </div>
          </div>
        )}

        {/* ==================== TAB 3: COMMUNITY IMPACT INTELLIGENCE ==================== */}
        {subTab === "impact" && impactData && (
          <div className="space-y-6">
            <div className="p-3.5 rounded-xl bg-charcoal-900 border border-charcoal-800 text-xs text-charcoal-300 flex items-center gap-2">
              <ShieldCheck className="w-4 h-4 text-bronze-400 shrink-0" />
              <span>
                {impactData.provenance_separation.recorded_transactions_note}{" "}
                {impactData.provenance_separation.no_fabricated_claims}
              </span>
            </div>

            <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
              {[
                { label: "Projected Procurement Value (Ref.)", val: `AED ${impactData.recorded_simulated_kpis.local_producer_revenue_aed.toLocaleString()}` },
                { label: "Participating Producers", val: `${impactData.recorded_simulated_kpis.participating_producers} / ${impactData.recorded_simulated_kpis.total_registered_producers}` },
                { label: "Post-Festival Order Share", val: `${Math.round(impactData.recorded_simulated_kpis.post_festival_order_share * 100)}%` },
                { label: "Repeat-Purchase Rate", val: `${Math.round(impactData.recorded_simulated_kpis.repeat_purchase_rate * 100)}%` },
                { label: "Fulfilment Rate", val: `${Math.round(impactData.recorded_simulated_kpis.fulfilment_rate * 100)}%` },
                { label: "Supplier HHI Concentration", val: String(impactData.recorded_simulated_kpis.supplier_concentration_hhi) },
                { label: "Revenue Gini Coefficient", val: String(impactData.recorded_simulated_kpis.revenue_gini_coefficient) },
                { label: "Local Value Retained", val: `${impactData.recorded_simulated_kpis.estimated_local_value_retained_pct}%` },
              ].map((k, i) => (
                <div key={i} className="bg-charcoal-900 border border-charcoal-800 rounded-xl p-4">
                  <div className="text-[11px] text-charcoal-400">{k.label}</div>
                  <div className="font-mono text-lg font-semibold text-white mt-1">{k.val}</div>
                </div>
              ))}
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="bg-charcoal-900 border border-charcoal-800 rounded-2xl p-5">
                <h3 className="font-display text-xl text-white mb-3">Revenue Distribution by Producer (AED)</h3>
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={impactData.revenue_distribution} layout="vertical">
                      <CartesianGrid strokeDasharray="3 3" stroke="#232C29" />
                      <XAxis type="number" tick={{ fontSize: 10, fill: "#A8B7B1" }} />
                      <YAxis
                        type="category"
                        dataKey="producer_name_en"
                        width={145}
                        tick={{ fontSize: 10, fill: "#E4F0EB" }}
                      />
                      <Tooltip contentStyle={{ backgroundColor: "#151A19", borderColor: "#323E3A" }} />
                      <Bar dataKey="revenue_aed" name="Revenue (AED)" fill="#3D9175" radius={[0, 4, 4, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="bg-charcoal-900 border border-charcoal-800 rounded-2xl p-5 space-y-3">
                <h3 className="font-display text-xl text-white">Documented KPI Formula Registry</h3>
                <div className="space-y-2 text-xs">
                  {impactData.kpi_formulas.map((f: any, i: number) => (
                    <div key={i} className="p-2.5 rounded-lg bg-charcoal-950 border border-charcoal-800">
                      <div className="font-semibold text-bronze-400">{f.kpi}</div>
                      <div className="font-mono text-[11px] text-charcoal-300 mt-0.5">{f.formula}</div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* ==================== TAB 4: RESEARCH & MODEL VALIDATION ==================== */}
        {subTab === "research" && researchData && (
          <div className="space-y-6">
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="bg-charcoal-900 border border-charcoal-800 rounded-2xl p-5 space-y-3">
                <h3 className="font-display text-xl text-white">MILP Mathematical Formulation</h3>
                <div className="space-y-2 text-xs font-mono text-charcoal-300">
                  <div className="text-bronze-400 font-sans font-semibold">Decision Variables</div>
                  {researchData.optimization_formulation.decision_variables?.map((v: string, i: number) => (
                    <div key={i}>• {v}</div>
                  ))}
                  <div className="text-bronze-400 font-sans font-semibold pt-2">Constraints</div>
                  {researchData.optimization_formulation.constraints?.map((c: string, i: number) => (
                    <div key={i}>• {c}</div>
                  ))}
                </div>
              </div>

              <div className="bg-charcoal-900 border border-charcoal-800 rounded-2xl p-5 space-y-3">
                <h3 className="font-display text-xl text-white">Live Fairness–Cost Trade-Off (200 Boxes)</h3>
                <table className="w-full text-xs font-mono">
                  <thead>
                    <tr className="border-b border-charcoal-800 text-charcoal-400">
                      <th className="py-2 text-start">Policy</th>
                      <th className="py-2 text-end">Cost (AED)</th>
                      <th className="py-2 text-end">Small %</th>
                      <th className="py-2 text-end">HHI</th>
                      <th className="py-2 text-end">Runtime</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-charcoal-800">
                    {researchData.fairness_cost_tradeoffs.map((tr: any, i: number) => (
                      <tr key={i}>
                        <td className="py-2 font-sans text-white">{tr.scenario}</td>
                        <td className="py-2 text-end">{tr.summary.total_cost_aed}</td>
                        <td className="py-2 text-end text-palm-400">
                          {Math.round(tr.summary.small_producer_unit_share * 100)}%
                        </td>
                        <td className="py-2 text-end text-bronze-400">{tr.summary.hhi_concentration}</td>
                        <td className="py-2 text-end">{tr.runtime_ms}ms</td>
                      </tr>
                    ))}
                  </tbody>
                </table>

                <h4 className="font-display text-lg text-white pt-3">
                  Forecasting Holdout Evaluation (Chronological 80/20)
                </h4>
                <table className="w-full text-xs font-mono">
                  <thead>
                    <tr className="border-b border-charcoal-800 text-charcoal-400">
                      <th className="py-1.5 text-start">Model</th>
                      <th className="py-1.5 text-end">MAE</th>
                      <th className="py-1.5 text-end">RMSE</th>
                      <th className="py-1.5 text-end">WAPE (%)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-charcoal-800">
                    {Object.entries(researchData.forecasting_validation.evaluation).map(
                      ([name, m]: [string, any]) => (
                        <tr key={name}>
                          <td className="py-1.5 text-white">{name}</td>
                          <td className="py-1.5 text-end">{m.mae}</td>
                          <td className="py-1.5 text-end">{m.rmse}</td>
                          <td className="py-1.5 text-end text-bronze-400">{m.wape_pct}%</td>
                        </tr>
                      )
                    )}
                  </tbody>
                </table>
              </div>
            </div>

            <div className="bg-charcoal-900 border border-charcoal-800 rounded-2xl p-5 space-y-2">
              <h3 className="font-display text-xl text-white">Model Limitations & Pending Validation</h3>
              <ul className="space-y-1.5 text-xs text-charcoal-300 list-disc ps-5">
                {researchData.limitations_and_pending.map((lim: string, i: number) => (
                  <li key={i}>{lim}</li>
                ))}
              </ul>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
