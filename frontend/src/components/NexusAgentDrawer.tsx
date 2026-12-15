"use client";

import React, { useState } from "react";
import { X, Send, Wrench, CheckCircle2, ShieldAlert, Sparkles } from "lucide-react";
import { api } from "@/lib/api";
import { useLang } from "@/lib/i18n";

interface AgentMessage {
  role: "user" | "assistant";
  text: string;
  traces?: any[];
  confirmation_card?: any;
  confirmed?: boolean;
}

interface Props {
  open: boolean;
  onClose: () => void;
  activeRole: string;
  onOrderConfirmed?: () => void;
}

export function NexusAgentDrawer({ open, onClose, activeRole, onOrderConfirmed }: Props) {
  const { lang, t } = useLang();
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState<AgentMessage[]>([]);

  if (!open) return null;

  const quickPrompts =
    lang === "ar"
      ? [
          "أحتاج 200 صندوق تمور فاخرة لشركة بميزانية 8000 درهم مع أولوية لصغار المنتجين في ليوا",
          "ما هي توقعات الطلب وخطر نفاد المخزون لصناديق التمور؟",
          "اعرض مؤشرات الأثر المجتمعي ومقارنة المورد الواحد",
        ]
      : [
          "I need 200 premium Emirati date gift boxes for a corporate event, with a budget of AED 8,000. Prioritize small producers from Liwa and show me the best allocation.",
          "Forecast 14-day demand and stockout risk for date gift boxes.",
          "Show community impact KPIs and HHI concentration vs single-supplier.",
        ];

  async function sendMessage(text: string) {
    const trimmed = text.trim();
    if (!trimmed || loading) return;
    setInput("");
    setMessages((prev) => [...prev, { role: "user", text: trimmed }]);
    setLoading(true);
    try {
      const res = await api.agentChat({
        message: trimmed,
        lang,
        role: activeRole,
      });
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: res.reply,
          traces: res.tool_executions,
          confirmation_card: res.confirmation_card,
        },
      ]);
    } catch (err: any) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: `Error: ${err.message || "Agent call failed"}` },
      ]);
    } finally {
      setLoading(false);
    }
  }

  async function handleConfirmOrder(orderId: string, idx: number) {
    try {
      await api.confirmOrder(orderId);
      setMessages((prev) =>
        prev.map((m, i) => (i === idx ? { ...m, confirmed: true } : m))
      );
      onOrderConfirmed?.();
    } catch (err: any) {
      alert(err.message || "Failed to confirm order");
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/50 backdrop-blur-xs">
      <div className="w-full max-w-lg bg-sand-50 text-palm-950 h-full flex flex-col shadow-2xl border-s border-sand-300">
        {/* Header */}
        <div className="p-4 bg-palm-950 text-sand-50 flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2 font-display text-xl font-semibold">
              <Sparkles className="w-4 h-4 text-bronze-400" />
              {t("agentTitle")}
            </div>
            <p className="text-[11px] text-sand-300 mt-0.5">{t("agentSub")}</p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-palm-800 text-sand-200"
            aria-label="Close Nexus Intelligence"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.length === 0 && (
            <div className="space-y-3">
              <p className="text-xs font-medium uppercase tracking-wider text-sand-700">
                {lang === "ar" ? "أمثلة سريعة متصلة بالأدوات الحية" : "Try a live tool-connected query"}
              </p>
              {quickPrompts.map((p, i) => (
                <button
                  key={i}
                  type="button"
                  onClick={() => sendMessage(p)}
                  className="w-full text-start p-3 rounded-xl bg-white border border-sand-200 hover:border-bronze-500 text-xs sm:text-sm text-palm-900 transition-colors shadow-xs"
                >
                  {p}
                </button>
              ))}
            </div>
          )}

          {messages.map((m, idx) => (
            <div
              key={idx}
              className={`flex flex-col ${
                m.role === "user" ? "items-end" : "items-start"
              }`}
            >
              <div
                className={`max-w-[92%] rounded-2xl px-4 py-3 text-sm whitespace-pre-line ${
                  m.role === "user"
                    ? "bg-palm-900 text-sand-50"
                    : "bg-white border border-sand-200 text-palm-950 shadow-xs"
                }`}
              >
                {m.text}
              </div>

              {/* Visible Multi-step Tool Execution Trace */}
              {m.traces && m.traces.length > 0 && (
                <div className="mt-2 w-full max-w-[92%] space-y-1.5">
                  {m.traces.map((tr, ti) => (
                    <div
                      key={ti}
                      className="flex items-start gap-2 px-2.5 py-1.5 rounded-lg bg-sand-100 border border-sand-200 text-[11px] font-mono text-palm-900"
                    >
                      <Wrench className="w-3.5 h-3.5 text-bronze-600 shrink-0 mt-0.5" />
                      <div className="min-w-0">
                        <span className="font-semibold">{tr.tool}</span>
                        <span className="text-sand-700"> ({tr.latency_ms}ms)</span>
                        {tr.summary && (
                          <div className="text-palm-800 font-sans mt-0.5">{tr.summary}</div>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {/* Explicit Human Confirmation Gate */}
              {m.confirmation_card && (
                <div className="mt-2 w-full max-w-[92%] p-3 rounded-xl bg-bronze-100/70 border border-bronze-400/60">
                  <div className="flex items-center gap-2 text-xs font-semibold text-sand-950">
                    <ShieldAlert className="w-4 h-4 text-bronze-700" />
                    {lang === "ar"
                      ? "مطلوب موافقة صريحة قبل تأكيد الطلب"
                      : "Explicit Confirmation Required"}
                  </div>
                  <div className="text-xs text-sand-900 mt-1 font-mono">
                    Draft: {m.confirmation_card.order_id} • {m.confirmation_card.fulfilled_units} units • AED{" "}
                    {Number(m.confirmation_card.total_cost_aed).toLocaleString()}
                  </div>
                  {m.confirmed ? (
                    <div className="mt-2 inline-flex items-center gap-1.5 text-xs font-semibold text-palm-800">
                      <CheckCircle2 className="w-4 h-4" />
                      {lang === "ar" ? "تم تأكيد طلب المحاكاة" : "Simulated Order Confirmed"}
                    </div>
                  ) : (
                    <button
                      type="button"
                      onClick={() => handleConfirmOrder(m.confirmation_card.order_id, idx)}
                      className="mt-2 px-3 py-1.5 rounded-lg bg-palm-900 text-sand-50 text-xs font-medium hover:bg-palm-800"
                    >
                      {t("confirmDraftOrder")}
                    </button>
                  )}
                </div>
              )}
            </div>
          ))}

          {loading && (
            <div className="text-xs font-mono text-sand-700 animate-pulse">
              {lang === "ar" ? "جارٍ استدعاء الأدوات الحية..." : "Executing live tools..."}
            </div>
          )}
        </div>

        {/* Input */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage(input);
          }}
          className="p-3 border-t border-sand-200 bg-white flex gap-2"
        >
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={t("agentPlaceholder")}
            className="flex-1 px-3 py-2 rounded-lg border border-sand-300 text-sm focus:outline-none focus:border-palm-700"
          />
          <button
            type="submit"
            disabled={loading}
            className="px-4 py-2 rounded-lg bg-palm-900 text-sand-50 text-sm font-medium hover:bg-palm-800 disabled:opacity-50 flex items-center gap-1.5"
          >
            <Send className="w-4 h-4" />
            <span>{t("send")}</span>
          </button>
        </form>
      </div>
    </div>
  );
}
