"use client";

import React, { useEffect, useState } from "react";
import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  CartesianGrid,
} from "recharts";
import {
  AlertTriangle,
  CheckCircle2,
  Plus,
  Save,
  TrendingUp,
  Package,
  Users,
} from "lucide-react";
import { api } from "@/lib/api";
import { useLang } from "@/lib/i18n";

export function BusinessCopilot() {
  const { lang, t } = useLang();
  const [producers, setProducers] = useState<any[]>([]);
  const [selectedId, setSelectedId] = useState("prod-mezairaa-dates");
  const [dash, setDash] = useState<any | null>(null);
  const [forecast, setForecast] = useState<any | null>(null);
  const [edits, setEdits] = useState<Record<string, any>>({});
  const [notice, setNotice] = useState<string | null>(null);

  // Scenario simulator sliders
  const [festMult, setFestMult] = useState(1.0);
  const [repeatLift, setRepeatLift] = useState(15);
  const [capOverride, setCapOverride] = useState<number | "">("");

  // Simplified Onboarding modal
  const [showOnboard, setShowOnboard] = useState(false);
  const [newBiz, setNewBiz] = useState({
    name_en: "",
    name_ar: "",
    town_en: "Mezaira'a, Liwa",
    town_ar: "مزيرعة، ليوا",
    category: "dates",
    initial_inventory: 30,
    initial_daily_capacity: 6,
    initial_unit_price_aed: 38,
    initial_unit_cost_aed: 22,
  });

  async function loadAll(pid: string) {
    const [pList, d] = await Promise.all([
      api.listProducers(),
      api.businessDashboard(pid),
    ]);
    setProducers(pList);
    setDash(d);
    setForecast(d.forecast);
    const map: Record<string, any> = {};
    for (const item of d.inventory) {
      map[item.product_id] = {
        inventory_units: item.inventory_units,
        daily_capacity_units: item.daily_capacity_units,
        lead_time_days: item.lead_time_days,
        unit_price_aed: item.unit_price_aed,
        unit_cost_aed: item.unit_cost_aed,
      };
    }
    setEdits(map);
  }

  useEffect(() => {
    loadAll(selectedId);
  }, [selectedId]);

  async function runScenario() {
    if (!dash) return;
    const primaryProd = dash.inventory?.[0]?.product_id || "prod-sku-date-box";
    const fc = await api.forecast({
      product_id: primaryProd,
      producer_id: selectedId,
      horizon_days: 14,
      festival_multiplier: festMult,
      repeat_lift_pct: repeatLift,
      daily_capacity_override: capOverride === "" ? undefined : Number(capOverride),
    });
    setForecast(fc);
  }

  async function handleSaveListing(productId: string) {
    const payload = edits[productId];
    if (!payload) return;
    await api.updateInventory(selectedId, productId, payload);
    setNotice(lang === "ar" ? "تم حفظ تحديث المخزون والطاقة بنجاح." : "Inventory, capacity & margin updated.");
    await loadAll(selectedId);
  }

  async function handleToggleAvailability() {
    if (!dash) return;
    await api.setProducerAvailability(selectedId, !dash.producer.is_available);
    await loadAll(selectedId);
  }

  async function handleOnboard(e: React.FormEvent) {
    e.preventDefault();
    const res = await api.onboardProducer(newBiz);
    setShowOnboard(false);
    setNotice(
      lang === "ar"
        ? `تم تسجيل النشاط بنجاح (رمز QR: ${res.qr_code_token}).`
        : `Onboarded new local business with QR token ${res.qr_code_token}.`
    );
    setSelectedId(res.id);
  }

  if (!dash) {
    return (
      <div className="max-w-7xl mx-auto px-6 py-16 text-center text-sm text-sand-700 font-mono">
        Loading Nexus Business Copilot...
      </div>
    );
  }

  const outlook = forecast?.inventory_outlook;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-6 sm:py-8 space-y-6">
      {/* Header & Producer Selector */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 bg-white p-5 rounded-2xl border border-sand-200 shadow-xs">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-semibold text-palm-950">
            {t("bizTitle")}
          </h1>
          <p className="text-xs sm:text-sm text-sand-700 mt-0.5">{t("bizSub")}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2 w-full sm:w-auto max-w-full min-w-0">
          <select
            aria-label={t("selectProducer")}
            value={selectedId}
            onChange={(e) => setSelectedId(e.target.value)}
            className="w-full sm:w-auto max-w-full min-w-0 px-3 py-2 rounded-xl border border-sand-300 bg-sand-50 text-sm font-medium text-palm-950"
          >
            {producers.map((p) => (
              <option key={p.id} value={p.id}>
                {lang === "ar" ? p.name_ar : p.name_en}
              </option>
            ))}
          </select>

          <button
            type="button"
            onClick={handleToggleAvailability}
            className={`px-3 py-2 rounded-xl text-xs font-semibold border transition-colors ${
              dash.producer.is_available
                ? "bg-palm-100 border-palm-500/40 text-palm-900"
                : "bg-red-50 border-red-300 text-red-800"
            }`}
          >
            {dash.producer.is_available ? t("available") : t("unavailable")}
          </button>

          <button
            type="button"
            onClick={() => setShowOnboard(true)}
            className="px-3.5 py-2 rounded-xl bg-palm-900 text-sand-50 text-xs font-medium hover:bg-palm-800 inline-flex items-center gap-1.5"
          >
            <Plus className="w-4 h-4" />
            {t("onboardBtn")}
          </button>
        </div>
      </div>

      {notice && (
        <div className="p-3.5 rounded-xl bg-palm-50 border border-palm-500/40 text-palm-950 text-sm flex items-center justify-between">
          <span className="flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-palm-700" />
            {notice}
          </span>
          <button type="button" onClick={() => setNotice(null)} className="text-xs underline">
            ✕
          </button>
        </div>
      )}

      {/* Prioritized Next Actions (Clear, Action-Oriented) */}
      <section className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {dash.next_actions.map((act: any, i: number) => (
          <div
            key={i}
            className={`p-4 rounded-2xl border ${
              act.priority === "high"
                ? "bg-amber-50/80 border-amber-300"
                : "bg-white border-sand-200"
            }`}
          >
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-bronze-700">
              {act.priority === "high" ? (
                <AlertTriangle className="w-4 h-4 text-amber-600" />
              ) : (
                <TrendingUp className="w-4 h-4 text-palm-700" />
              )}
              {act.priority}
            </div>
            <div className="font-semibold text-sm text-palm-950 mt-1.5">
              {lang === "ar" ? act.title_ar : act.title_en}
            </div>
            <p className="text-xs text-sand-700 mt-1">
              {lang === "ar" ? act.detail_ar : act.detail_en}
            </p>
          </div>
        ))}
      </section>

      {/* Business KPIs */}
      <section className="grid grid-cols-2 lg:grid-cols-5 gap-3">
        {[
          {
            label: lang === "ar" ? "الإيرادات (محاكاة)" : "Recorded Revenue (Sim.)",
            val: `AED ${Number(dash.kpis.recorded_revenue_aed).toLocaleString()}`,
          },
          {
            label: lang === "ar" ? "هامش الربح الإجمالي" : "Gross Margin",
            val: `${dash.kpis.gross_margin_pct}% (AED ${dash.kpis.recorded_gross_margin_aed})`,
          },
          {
            label: lang === "ar" ? "الطلبات التعاونية" : "Cooperative Orders",
            val: `${dash.kpis.cooperative_orders_count} / ${dash.kpis.incoming_orders_count}`,
          },
          {
            label: lang === "ar" ? "حفظ في جواز ليوا" : "Passport Saves",
            val: String(dash.kpis.passport_saves_count),
          },
          {
            label: lang === "ar" ? "خطر نفاد المخزون" : "Stockout Risk",
            val: String(dash.kpis.stockout_risk_level).toUpperCase(),
          },
        ].map((k, idx) => (
          <div key={idx} className="bg-white rounded-xl border border-sand-200 p-4">
            <div className="text-[11px] text-sand-700">{k.label}</div>
            <div className="font-mono text-base sm:text-lg font-semibold text-palm-950 mt-1">
              {k.val}
            </div>
          </div>
        ))}
      </section>

      {/* Inventory & Margin Management */}
      <section className="bg-white rounded-2xl border border-sand-200 p-5 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="font-display text-2xl font-semibold text-palm-950 flex items-center gap-2">
            <Package className="w-5 h-5 text-bronze-600" />
            {t("inventoryTitle")}
          </h2>
          <span className="text-xs font-mono text-sand-700">
            QR: {dash.producer.qr_code_token}
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-sm text-start">
            <thead>
              <tr className="border-b border-sand-200 text-xs text-sand-700">
                <th className="py-2 text-start">Product</th>
                <th className="py-2 text-start">Stock</th>
                <th className="py-2 text-start">Daily Cap</th>
                <th className="py-2 text-start">Lead (d)</th>
                <th className="py-2 text-start">Price (AED)</th>
                <th className="py-2 text-start">Unit Cost (AED)</th>
                <th className="py-2 text-start">Margin</th>
                <th className="py-2 text-end">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-sand-100">
              {dash.inventory.map((item: any) => {
                const ed = edits[item.product_id] || item;
                const liveMargin =
                  ed.unit_price_aed > 0
                    ? (((ed.unit_price_aed - ed.unit_cost_aed) / ed.unit_price_aed) * 100).toFixed(1)
                    : "0.0";
                return (
                  <tr key={item.product_id}>
                    <td className="py-2.5 pe-3 font-medium text-palm-950">
                      {lang === "ar" ? item.name_ar : item.name_en}
                    </td>
                    <td className="py-2.5 pe-2">
                      <input
                        type="number"
                        value={ed.inventory_units}
                        onChange={(e) =>
                          setEdits((p) => ({
                            ...p,
                            [item.product_id]: { ...ed, inventory_units: Number(e.target.value) },
                          }))
                        }
                        className="w-20 px-2 py-1 rounded border border-sand-300 font-mono text-xs"
                      />
                    </td>
                    <td className="py-2.5 pe-2">
                      <input
                        type="number"
                        value={ed.daily_capacity_units}
                        onChange={(e) =>
                          setEdits((p) => ({
                            ...p,
                            [item.product_id]: { ...ed, daily_capacity_units: Number(e.target.value) },
                          }))
                        }
                        className="w-20 px-2 py-1 rounded border border-sand-300 font-mono text-xs"
                      />
                    </td>
                    <td className="py-2.5 pe-2">
                      <input
                        type="number"
                        value={ed.lead_time_days}
                        onChange={(e) =>
                          setEdits((p) => ({
                            ...p,
                            [item.product_id]: { ...ed, lead_time_days: Number(e.target.value) },
                          }))
                        }
                        className="w-16 px-2 py-1 rounded border border-sand-300 font-mono text-xs"
                      />
                    </td>
                    <td className="py-2.5 pe-2">
                      <input
                        type="number"
                        step="0.5"
                        value={ed.unit_price_aed}
                        onChange={(e) =>
                          setEdits((p) => ({
                            ...p,
                            [item.product_id]: { ...ed, unit_price_aed: Number(e.target.value) },
                          }))
                        }
                        className="w-20 px-2 py-1 rounded border border-sand-300 font-mono text-xs"
                      />
                    </td>
                    <td className="py-2.5 pe-2">
                      <input
                        type="number"
                        step="0.5"
                        value={ed.unit_cost_aed}
                        onChange={(e) =>
                          setEdits((p) => ({
                            ...p,
                            [item.product_id]: { ...ed, unit_cost_aed: Number(e.target.value) },
                          }))
                        }
                        className="w-20 px-2 py-1 rounded border border-sand-300 font-mono text-xs"
                      />
                    </td>
                    <td className="py-2.5 pe-2 font-mono text-xs font-semibold text-palm-800">
                      {liveMargin}%
                    </td>
                    <td className="py-2.5 text-end">
                      <button
                        type="button"
                        onClick={() => handleSaveListing(item.product_id)}
                        className="px-2.5 py-1 rounded-lg bg-palm-900 text-sand-50 text-xs hover:bg-palm-800 inline-flex items-center gap-1"
                      >
                        <Save className="w-3.5 h-3.5" />
                        {t("saveInventory")}
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      {/* Demand Forecast + Interactive Scenario Simulator */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-8 bg-white rounded-2xl border border-sand-200 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-display text-2xl font-semibold text-palm-950">
                {t("forecastTitle")}
              </h2>
              <p className="text-[11px] text-sand-700">
                {forecast?.data_provenance?.disclaimer}
              </p>
            </div>
            {forecast?.evaluation && (
              <div className="text-[11px] font-mono bg-sand-100 px-3 py-1.5 rounded-lg text-palm-900">
                GBR WAPE: {forecast.evaluation.gradient_boosting.wape_pct}% vs Naive:{" "}
                {forecast.evaluation.seasonal_naive_t7.wape_pct}%
              </div>
            )}
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={forecast?.forecast || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#EDDDC7" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} tickFormatter={(v) => v.slice(5)} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Area
                  type="monotone"
                  dataKey="upper_p90"
                  stroke="none"
                  fill="#DFC4A2"
                  fillOpacity={0.35}
                  name="P90 Upper"
                />
                <Area
                  type="monotone"
                  dataKey="predicted_units"
                  stroke="#1C4A3A"
                  strokeWidth={2}
                  fill="#3D9175"
                  fillOpacity={0.25}
                  name="Predicted Units (P50)"
                />
                <Area
                  type="monotone"
                  dataKey="lower_p10"
                  stroke="#9A6B35"
                  strokeDasharray="3 3"
                  fill="none"
                  name="P10 Lower"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>

          {/* Scenario Controls */}
          <div className="grid grid-cols-1 sm:grid-cols-4 gap-3 pt-3 border-t border-sand-200 items-end">
            <div>
              <label className="text-[11px] text-sand-700 block">
                Festival Demand ({festMult.toFixed(2)}x)
              </label>
              <input
                type="range"
                min={0.6}
                max={1.8}
                step={0.1}
                value={festMult}
                onChange={(e) => setFestMult(Number(e.target.value))}
                className="w-full accent-palm-800"
              />
            </div>
            <div>
              <label className="text-[11px] text-sand-700 block">
                Passport Repeat Lift (+{repeatLift}%)
              </label>
              <input
                type="range"
                min={0}
                max={60}
                step={5}
                value={repeatLift}
                onChange={(e) => setRepeatLift(Number(e.target.value))}
                className="w-full accent-palm-800"
              />
            </div>
            <div>
              <label className="text-[11px] text-sand-700 block">Daily Cap Override</label>
              <input
                type="number"
                placeholder={String(outlook?.daily_production_capacity || 8)}
                value={capOverride}
                onChange={(e) => setCapOverride(e.target.value === "" ? "" : Number(e.target.value))}
                className="w-full px-2.5 py-1.5 rounded-lg border border-sand-300 text-xs font-mono"
              />
            </div>
            <button
              type="button"
              onClick={runScenario}
              className="px-3 py-2 rounded-xl bg-palm-900 text-sand-50 text-xs font-medium hover:bg-palm-800"
            >
              {lang === "ar" ? "تحديث المحاكاة" : "Simulate Scenario"}
            </button>
          </div>
        </div>

        {/* Incoming Orders */}
        <div className="lg:col-span-4 bg-white rounded-2xl border border-sand-200 p-5 space-y-3">
          <h2 className="font-display text-2xl font-semibold text-palm-950 flex items-center gap-2">
            <Users className="w-5 h-5 text-bronze-600" />
            {t("incomingOrdersTitle")}
          </h2>
          <div className="space-y-2.5 max-h-80 overflow-y-auto">
            {dash.incoming_orders.length === 0 ? (
              <p className="text-xs text-sand-700">No orders allocated yet.</p>
            ) : (
              dash.incoming_orders.map((ord: any, i: number) => (
                <div key={i} className="p-3 rounded-xl bg-sand-50 border border-sand-200 text-xs space-y-1">
                  <div className="flex items-center justify-between font-semibold text-palm-950">
                    <span>{ord.buyer_name}</span>
                    <span className="font-mono text-palm-800">AED {ord.procurement_cost_aed}</span>
                  </div>
                  <div className="text-sand-700">
                    {lang === "ar" ? ord.product_name_ar : ord.product_name_en} •{" "}
                    <span className="font-mono font-semibold">{ord.allocated_units} u</span>
                  </div>
                  <div className="flex items-center justify-between text-[11px] font-mono text-bronze-700">
                    <span>{ord.order_type}</span>
                    <span>{ord.order_status}</span>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </section>

      {/* Simplified Producer Onboarding Modal */}
      {showOnboard && (
        <div className="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4">
          <form
            onSubmit={handleOnboard}
            className="bg-white rounded-2xl max-w-md w-full p-6 space-y-4 shadow-2xl border border-sand-300"
          >
            <h3 className="font-display text-2xl font-semibold text-palm-950">
              {t("onboardBtn")}
            </h3>
            <div className="space-y-3 text-sm">
              <input
                required
                placeholder="Business Name (English)"
                value={newBiz.name_en}
                onChange={(e) => setNewBiz({ ...newBiz, name_en: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-sand-300"
              />
              <input
                required
                placeholder="اسم النشاط (بالعربية)"
                value={newBiz.name_ar}
                onChange={(e) => setNewBiz({ ...newBiz, name_ar: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-sand-300"
              />
              <div className="grid grid-cols-2 gap-2">
                <input
                  type="number"
                  placeholder="Initial Stock"
                  value={newBiz.initial_inventory}
                  onChange={(e) => setNewBiz({ ...newBiz, initial_inventory: Number(e.target.value) })}
                  className="px-3 py-2 rounded-lg border border-sand-300"
                />
                <input
                  type="number"
                  placeholder="Daily Capacity"
                  value={newBiz.initial_daily_capacity}
                  onChange={(e) => setNewBiz({ ...newBiz, initial_daily_capacity: Number(e.target.value) })}
                  className="px-3 py-2 rounded-lg border border-sand-300"
                />
              </div>
              <div className="grid grid-cols-2 gap-2">
                <input
                  type="number"
                  placeholder="Unit Price (AED)"
                  value={newBiz.initial_unit_price_aed}
                  onChange={(e) => setNewBiz({ ...newBiz, initial_unit_price_aed: Number(e.target.value) })}
                  className="px-3 py-2 rounded-lg border border-sand-300"
                />
                <input
                  type="number"
                  placeholder="Unit Cost (AED)"
                  value={newBiz.initial_unit_cost_aed}
                  onChange={(e) => setNewBiz({ ...newBiz, initial_unit_cost_aed: Number(e.target.value) })}
                  className="px-3 py-2 rounded-lg border border-sand-300"
                />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setShowOnboard(false)}
                className="px-4 py-2 rounded-lg border border-sand-300 text-xs"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-4 py-2 rounded-lg bg-palm-900 text-sand-50 text-xs font-medium"
              >
                Create & Generate QR
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
