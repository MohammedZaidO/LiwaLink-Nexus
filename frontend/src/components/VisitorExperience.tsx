"use client";

import React, { useEffect, useState } from "react";
import { QRCodeSVG } from "qrcode.react";
import {
  QrCode,
  Search,
  CheckCircle2,
  MapPin,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  ShoppingBag,
  Calendar,
} from "lucide-react";
import { api } from "@/lib/api";
import { useLang } from "@/lib/i18n";

export function VisitorExperience() {
  const { lang, t } = useLang();
  const [producers, setProducers] = useState<any[]>([]);
  const [passport, setPassport] = useState<any | null>(null);
  const [recs, setRecs] = useState<any | null>(null);
  const [selectedQrProducer, setSelectedQrProducer] = useState<any | null>(null);

  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("");
  const [budget, setBudget] = useState("");
  const [journeyStage, setJourneyStage] = useState<"at_festival" | "post_festival">("at_festival");
  const [orderNotice, setOrderNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function loadInitial() {
    const [pList, pass, recRes] = await Promise.all([
      api.listProducers(),
      api.getPassport("passport-demo-01"),
      api.recommendations({ passport_id: "passport-demo-01", season_context: journeyStage }),
    ]);
    setProducers(pList);
    setPassport(pass);
    setJourneyStage(pass.journey_stage === "post_festival" ? "post_festival" : "at_festival");
    setRecs(recRes);
    if (!selectedQrProducer && pList.length > 0) {
      setSelectedQrProducer(pList[0]);
    }
  }

  useEffect(() => {
    loadInitial();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function runSearch(e?: React.FormEvent) {
    e?.preventDefault();
    const res = await api.recommendations({
      query,
      passport_id: passport?.id || "passport-demo-01",
      budget_aed: budget ? Number(budget) : undefined,
      category: category || undefined,
      season_context: journeyStage,
    });
    setRecs(res);
  }

  async function handleStageChange(stage: "at_festival" | "post_festival") {
    setJourneyStage(stage);
    if (passport) {
      const updated = await api.updatePassportConsent(passport.id, {
        consent_followup: passport.consent_followup,
        consent_channel: passport.consent_channel,
        journey_stage: stage,
      });
      setPassport(updated);
    }
    const res = await api.recommendations({
      query,
      passport_id: passport?.id || "passport-demo-01",
      budget_aed: budget ? Number(budget) : undefined,
      category: category || undefined,
      season_context: stage,
    });
    setRecs(res);
  }

  async function handleConsentToggle(checked: boolean) {
    if (!passport) return;
    const updated = await api.updatePassportConsent(passport.id, {
      consent_followup: checked,
      consent_channel: checked ? "whatsapp_opt_in" : "none",
      journey_stage: journeyStage,
    });
    setPassport(updated);
  }

  async function handleScanQr(producer: any) {
    if (!passport) return;
    setBusy(true);
    try {
      const updated = await api.stampPassport(passport.id, {
        qr_code_token: producer.qr_code_token,
      });
      setPassport(updated);
      setOrderNotice(
        lang === "ar"
          ? `تم مسح رمز ${producer.name_ar} وحفظه في جواز ليوا الرقمي.`
          : `Scanned ${producer.name_en} (${producer.qr_code_token}) and saved to your Digital Liwa Passport.`
      );
      await runSearch();
    } finally {
      setBusy(false);
    }
  }

  async function handleSimulatedOrder(
    productId: string,
    producerId: string,
    productName: string,
    isRepeat: boolean,
    customQty?: number,
    deadlineDays: number = 5
  ) {
    setBusy(true);
    try {
      const qty = customQty ?? (isRepeat ? 3 : 2);
      const res = await api.createOrder({
        idempotency_key: `vis-${passport?.id || "guest"}-${producerId}-${productId}-${Date.now()}`,
        order_type: isRepeat ? "visitor_repeat" : "visitor_direct",
        buyer_name: passport?.visitor_alias || "Festival Visitor (Simulated)",
        buyer_segment: "visitor",
        passport_id: passport?.id,
        season_context: journeyStage,
        is_repeat_order: isRepeat,
        preferred_producer_id: producerId,
        items: [{ product_id: productId, quantity: qty }],
        deadline_days: deadlineDays,
        auto_confirm: true,
      });
      const updatedPass = await api.getPassport(passport.id);
      setPassport(updatedPass);
      setOrderNotice(
        lang === "ar"
          ? `تم تأكيد طلب المحاكاة (${res.id}) لـ ${productName} — الإجمالي ${res.total_cost_aed} درهم (لا يوجد دفع حقيقي).`
          : `Simulated ${isRepeat ? "post-festival repeat " : ""}order ${res.id} confirmed for ${productName} — AED ${res.total_cost_aed} (prototype simulation, no payment processed).`
      );
    } catch (err: any) {
      setOrderNotice(`Error: ${err.message}`);
    } finally {
      setBusy(false);
    }
  }

  const categories = [
    { id: "", label: t("allCategories") },
    { id: "dates", label: t("dates") },
    { id: "handicrafts", label: t("handicrafts") },
    { id: "honey", label: t("honey") },
    { id: "coffee_spices", label: t("coffee_spices") },
    { id: "experiences", label: t("experiences") },
  ];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 py-6 sm:py-10 space-y-8">
      {/* Editorial Hero + Simulated Journey Switcher */}
      <section className="rounded-3xl bg-gradient-to-br from-palm-950 via-palm-900 to-palm-800 text-sand-50 p-6 sm:p-10 relative overflow-hidden border border-palm-800 shadow-lg">
        <div className="max-w-3xl space-y-4">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-palm-800/80 border border-bronze-500/40 text-xs text-bronze-400 font-medium">
            <MapPin className="w-3.5 h-3.5" />
            {lang === "ar" ? "الظفرة • واحة ليوا • الإمارات العربية المتحدة" : "Al Dhafra • Liwa Oasis • UAE"}
          </div>
          <h1 className="font-display text-3xl sm:text-5xl font-semibold leading-tight tracking-tight">
            {t("visitorHeroTitle")}
          </h1>
          <p className="text-sm sm:text-base text-sand-200 leading-relaxed max-w-2xl">
            {t("visitorHeroSub")}
          </p>

          {/* Journey Simulator Toggle (Scenario A) */}
          <div className="pt-2 flex flex-wrap items-center gap-2">
            <span className="text-xs uppercase tracking-wider text-sand-300 font-mono">
              {lang === "ar" ? "محاكاة رحلة الزائر:" : "Simulated Journey:"}
            </span>
            <div className="inline-flex rounded-xl bg-palm-950/70 p-1 border border-palm-700">
              <button
                type="button"
                onClick={() => handleStageChange("at_festival")}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                  journeyStage === "at_festival"
                    ? "bg-bronze-500 text-palm-950 font-semibold"
                    : "text-sand-200 hover:text-white"
                }`}
              >
                {t("stageFestival")}
              </button>
              <button
                type="button"
                onClick={() => handleStageChange("post_festival")}
                className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-colors ${
                  journeyStage === "post_festival"
                    ? "bg-bronze-500 text-palm-950 font-semibold"
                    : "text-sand-200 hover:text-white"
                }`}
              >
                {t("stagePostFestival")}
              </button>
            </div>
          </div>
        </div>
      </section>

      {orderNotice && (
        <div className="p-4 rounded-2xl bg-palm-50 border border-palm-500/40 text-palm-950 text-sm flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <CheckCircle2 className="w-5 h-5 text-palm-700 shrink-0" />
            <span>{orderNotice}</span>
          </div>
          <button
            type="button"
            onClick={() => setOrderNotice(null)}
            className="text-xs text-palm-700 hover:underline shrink-0"
          >
            {lang === "ar" ? "إغلاق" : "Dismiss"}
          </button>
        </div>
      )}

      {/* Digital Liwa Passport + Interactive Producer QR Scanner */}
      <section className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: Passport Card & Saved Producers */}
        <div className="lg:col-span-7 bg-white rounded-2xl border border-sand-200 p-5 sm:p-6 shadow-xs space-y-5">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <div className="flex items-center gap-2 text-palm-900 font-display text-2xl font-semibold">
                <QrCode className="w-5 h-5 text-bronze-600" />
                {t("passportTitle")}
              </div>
              <p className="text-xs text-sand-700 mt-1">{t("passportSub")}</p>
            </div>
            {passport && (
              <span className="px-3 py-1 rounded-full bg-sand-100 border border-sand-300 font-mono text-xs text-palm-900">
                {passport.visitor_alias} • {passport.stamps?.length || 0}{" "}
                {lang === "ar" ? "أختام" : "stamps"}
              </span>
            )}
          </div>

          {/* Consent Toggle */}
          {passport && (
            <label className="flex items-center gap-3 p-3 rounded-xl bg-sand-50 border border-sand-200 cursor-pointer">
              <input
                type="checkbox"
                checked={!!passport.consent_followup}
                onChange={(e) => handleConsentToggle(e.target.checked)}
                className="w-4 h-4 accent-palm-800 rounded"
              />
              <div className="text-xs text-palm-900 flex-1">
                <span className="font-medium">{t("consentLabel")}</span>
                <span className="block text-[11px] text-sand-700">
                  {passport.consent_followup
                    ? lang === "ar"
                      ? "مفعل بموافقتك (قناة تجريبية بدون إرسال فعلي)."
                      : "Opted-in (simulated consent only; no actual notifications sent)."
                    : lang === "ar"
                    ? "غير مفعل — لن يتم تسجيل أي تفضيل للمتابعة."
                    : "Off — zero follow-up preferences recorded."}
                </span>
              </div>
              <ShieldCheck className="w-4 h-4 text-palm-700 shrink-0" />
            </label>
          )}

          {/* Saved Producers List + 1-click Post-Festival Reorder */}
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-sand-700 mb-3">
              {t("savedProducers")} ({passport?.stamps?.length || 0})
            </h3>
            <div className="space-y-2.5">
              {passport?.stamps?.map((st: any) => (
                <div
                  key={st.producer_id}
                  className="p-3.5 rounded-xl bg-sand-50/70 border border-sand-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
                >
                  <div>
                    <div className="font-semibold text-sm text-palm-950">
                      {lang === "ar" ? st.producer_name_ar : st.producer_name_en}
                    </div>
                    <div className="text-xs text-sand-700 flex flex-wrap items-center gap-2 mt-0.5">
                      <span>{lang === "ar" ? st.town_ar : st.town_en}</span>
                      <span>•</span>
                      <span className="font-mono text-[11px]">{st.qr_code_token}</span>
                      {st.primary_product_name_en && (
                        <>
                          <span>•</span>
                          <span className="text-palm-800 font-medium">
                            {lang === "ar" ? st.primary_product_name_ar : st.primary_product_name_en} (AED {st.primary_product_price_aed})
                          </span>
                        </>
                      )}
                    </div>
                  </div>
                  <button
                    type="button"
                    disabled={busy || !st.primary_product_id}
                    onClick={() =>
                      handleSimulatedOrder(
                        st.primary_product_id || "prod-sku-date-box",
                        st.producer_id,
                        lang === "ar"
                          ? st.primary_product_name_ar || st.producer_name_ar
                          : st.primary_product_name_en || st.producer_name_en,
                        true,
                        Math.max(3, st.primary_product_moq || 1),
                        Math.max(5, st.primary_product_lead_time_days || 5)
                      )
                    }
                    className="px-3 py-1.5 rounded-lg bg-palm-900 text-sand-50 text-xs font-medium hover:bg-palm-800 inline-flex items-center gap-1.5 shrink-0"
                  >
                    <RefreshCw className="w-3.5 h-3.5" />
                    {t("repeatOrderBtn")}
                  </button>
                </div>
              ))}
            </div>
          </div>

          {/* Recent Passport Orders */}
          {passport?.orders?.length > 0 && (
            <div className="pt-3 border-t border-sand-200">
              <div className="text-xs font-semibold uppercase tracking-wider text-sand-700 mb-2">
                {lang === "ar" ? "سجل طلبات الجواز (محاكاة)" : "Passport Order History (Simulated)"}
              </div>
              <div className="space-y-1.5">
                {passport.orders.slice(0, 4).map((o: any) => (
                  <div
                    key={o.id}
                    className="flex items-center justify-between text-xs py-1.5 px-2.5 rounded-lg bg-white border border-sand-200 font-mono"
                  >
                    <span>
                      {o.id} ({o.season_context})
                    </span>
                    <span className="text-palm-800 font-semibold">
                      {o.fulfilled_units} u • AED {o.total_cost_aed}
                    </span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Right: Scannable Producer Booth QR Card */}
        <div className="lg:col-span-5 bg-sand-100 rounded-2xl border border-sand-300 p-5 sm:p-6 flex flex-col justify-between space-y-4">
          <div className="space-y-3">
            <div className="text-xs font-semibold uppercase tracking-wider text-bronze-700">
              {lang === "ar" ? "محاكي مسح رمز QR في جناح المهرجان" : "Festival Booth QR Code Simulator"}
            </div>
            <select
              aria-label="Select producer booth QR"
              value={selectedQrProducer?.id || ""}
              onChange={(e) => {
                const found = producers.find((p) => p.id === e.target.value);
                if (found) setSelectedQrProducer(found);
              }}
              className="w-full px-3 py-2 rounded-xl bg-white border border-sand-300 text-sm text-palm-950"
            >
              {producers.map((p) => (
                <option key={p.id} value={p.id}>
                  {lang === "ar" ? `${p.name_ar} — ${p.town_ar}` : `${p.name_en} — ${p.town_en}`}
                </option>
              ))}
            </select>

            {selectedQrProducer && (
              <div className="bg-white rounded-2xl p-5 border border-sand-200 flex flex-col items-center text-center space-y-3">
                <QRCodeSVG
                  value={`https://liwalink.local/qr/${selectedQrProducer.qr_code_token}`}
                  size={136}
                  bgColor="#FFFFFF"
                  fgColor="#14352A"
                />
                <div>
                  <div className="font-semibold text-sm text-palm-950">
                    {lang === "ar" ? selectedQrProducer.name_ar : selectedQrProducer.name_en}
                  </div>
                  <div className="text-xs font-mono text-bronze-700 mt-0.5">
                    {selectedQrProducer.qr_code_token}
                  </div>
                  <p className="text-xs text-sand-700 mt-2 line-clamp-2">
                    {lang === "ar" ? selectedQrProducer.story_ar : selectedQrProducer.story_en}
                  </p>
                </div>
              </div>
            )}
          </div>

          {selectedQrProducer && (
            <button
              type="button"
              disabled={busy}
              onClick={() => handleScanQr(selectedQrProducer)}
              className="w-full py-2.5 px-4 rounded-xl bg-palm-900 text-sand-50 text-sm font-semibold hover:bg-palm-800 transition-colors flex items-center justify-center gap-2"
            >
              <QrCode className="w-4 h-4" />
              {t("scanQrBtn")}
            </button>
          )}
        </div>
      </section>

      {/* Explainable Hybrid Recommendations & Discovery Catalog */}
      <section className="space-y-5">
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
          <div>
            <h2 className="font-display text-2xl sm:text-3xl font-semibold text-palm-950 flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-bronze-600" />
              {lang === "ar"
                ? "توصيات ذكية قابلة للتفسير ومنتجات الظفرة"
                : "Explainable Al Dhafra Recommendations"}
            </h2>
            <p className="text-xs text-sand-700 mt-1">
              {recs?.retrieval_mode === "tfidf_cosine_hybrid"
                ? "TF-IDF local semantic retrieval + availability, budget, passport & producer diversity."
                : "Hybrid availability, budget, passport & off-season discovery ranker."}
            </p>
          </div>

          <form onSubmit={runSearch} className="flex flex-wrap items-center gap-2">
            <div className="relative">
              <Search className="w-4 h-4 text-sand-700 absolute start-3 top-2.5" />
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder={t("searchPlaceholder")}
                className="ps-9 pe-3 py-2 rounded-xl bg-white border border-sand-300 text-sm w-60 sm:w-72"
              />
            </div>
            <input
              type="number"
              min={10}
              value={budget}
              onChange={(e) => setBudget(e.target.value)}
              placeholder={t("budgetLabel")}
              className="px-3 py-2 rounded-xl bg-white border border-sand-300 text-sm w-36"
            />
            <button
              type="submit"
              className="px-4 py-2 rounded-xl bg-palm-900 text-sand-50 text-sm font-medium hover:bg-palm-800"
            >
              {t("searchBtn")}
            </button>
          </form>
        </div>

        {/* Category Pills */}
        <div className="flex flex-wrap gap-2">
          {categories.map((c) => (
            <button
              key={c.id}
              type="button"
              onClick={async () => {
                setCategory(c.id);
                const res = await api.recommendations({
                  query,
                  passport_id: passport?.id || "passport-demo-01",
                  budget_aed: budget ? Number(budget) : undefined,
                  category: c.id || undefined,
                  season_context: journeyStage,
                });
                setRecs(res);
              }}
              className={`px-3.5 py-1.5 rounded-full text-xs font-medium border transition-colors ${
                category === c.id
                  ? "bg-palm-900 text-sand-50 border-palm-900"
                  : "bg-white text-palm-900 border-sand-300 hover:bg-sand-100"
              }`}
            >
              {c.label}
            </button>
          ))}
        </div>

        {/* Product Cards Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {recs?.recommendations?.map((item: any) => (
            <article
              key={`${item.producer_id}-${item.product_id}`}
              className="bg-white rounded-2xl border border-sand-200 p-5 flex flex-col justify-between shadow-xs hover:border-bronze-400 transition-colors"
            >
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <span className="px-2.5 py-0.5 rounded-full text-[11px] font-medium bg-sand-100 text-bronze-700 border border-sand-200">
                    {item.category === "experiences" ? (
                      <span className="inline-flex items-center gap-1">
                        <Calendar className="w-3 h-3" /> {t("offSeasonBadge")}
                      </span>
                    ) : (
                      item.category
                    )}
                  </span>
                  <span className="font-mono text-sm font-semibold text-palm-900">
                    AED {item.unit_price_aed.toFixed(2)}
                  </span>
                </div>

                <div>
                  <h3 className="font-display text-xl font-semibold text-palm-950 leading-snug">
                    {lang === "ar" ? item.product_name_ar : item.product_name_en}
                  </h3>
                  <div className="text-xs text-sand-700 mt-1">
                    {lang === "ar"
                      ? `${item.producer_name_ar} • ${item.town_ar}`
                      : `${item.producer_name_en} • ${item.town_en}`}
                  </div>
                </div>

                {/* Transparent Recommendation Explanations */}
                <div className="p-3 rounded-xl bg-sand-50 border border-sand-200 space-y-1">
                  <div className="text-[10px] font-semibold uppercase tracking-wider text-bronze-700">
                    {t("whyRecommended")}
                  </div>
                  {(lang === "ar" ? item.reasons_ar : item.reasons_en).map((r: string, i: number) => (
                    <div key={i} className="text-xs text-palm-900">
                      • {r}
                    </div>
                  ))}
                </div>
              </div>

              <div className="mt-4 pt-3 border-t border-sand-100 flex items-center justify-between gap-2">
                <span className="text-xs font-mono text-sand-700">
                  {item.inventory_units} {lang === "ar" ? "متوفر" : "in stock"} • {item.lead_time_days}d
                </span>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() =>
                    handleSimulatedOrder(
                      item.product_id,
                      item.producer_id,
                      lang === "ar" ? item.product_name_ar : item.product_name_en,
                      journeyStage === "post_festival"
                    )
                  }
                  className="px-3 py-1.5 rounded-lg bg-palm-900 text-sand-50 text-xs font-medium hover:bg-palm-800 inline-flex items-center gap-1.5"
                >
                  <ShoppingBag className="w-3.5 h-3.5" />
                  {t("orderSimulatedBtn")}
                </button>
              </div>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}
