"use client";

import React, { useEffect } from "react";
import { X, ShieldCheck, Database, Scale, AlertCircle } from "lucide-react";
import { useLang } from "@/lib/i18n";

interface AboutDataModalProps {
  open: boolean;
  onClose: () => void;
}

export function AboutDataModal({ open, onClose }: AboutDataModalProps) {
  const { lang } = useLang();
  const isAr = lang === "ar";

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="about-data-title"
      className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-6 bg-charcoal-950/80 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        className="w-full max-w-2xl rounded-2xl bg-sand-50 border border-sand-300 text-palm-950 shadow-2xl overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between px-5 py-4 bg-palm-950 text-sand-50">
          <div className="flex items-center gap-2.5">
            <Database className="w-5 h-5 text-bronze-400" />
            <h2 id="about-data-title" className="font-display text-2xl font-semibold">
              {isAr ? "حول البيانات ومساحة التقييم" : "About Our Data & Evaluation Workspace"}
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label={isAr ? "إغلاق" : "Close dialog"}
            className="p-1.5 rounded-lg text-sand-200 hover:bg-palm-900 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-5 sm:p-6 space-y-4 text-sm leading-relaxed max-h-[75vh] overflow-y-auto">
          <div className="rounded-xl bg-white border border-sand-200 p-4">
            <div className="flex items-center gap-2 font-semibold text-palm-950 mb-1">
              <ShieldCheck className="w-4 h-4 text-palm-700" />
              {isAr ? "منتج برمجي عامل مع بيانات مرجعية محاكاة" : "Working Software MVP • Synthetic Reference Dataset"}
            </div>
            <p className="text-sand-900 text-xs sm:text-sm">
              {isAr
                ? "LiwaLink Nexus هو منتج برمجي عامل. تستخدم مساحة التقييم هذه سجلات مرجعية محاكاة (بذرة حتمية seed=42) للمنتجين والمشتريات لتوضيح القدرات التشغيلية وتقييم السيناريوهات الاقتصادية. المعاملات التجارية والنتائج المالية توضيحية وليست إيرادات فعلية."
                : "LiwaLink Nexus is a working software MVP. This evaluation workspace uses a deterministic synthetic reference dataset (seed=42) of Al Dhafra producer profiles and procurement scenarios to evaluate operational capabilities. Financial figures represent illustrative projected procurement value, not realized commercial revenue."}
            </p>
          </div>

          <div className="rounded-xl bg-white border border-sand-200 p-4">
            <div className="flex items-center gap-2 font-semibold text-palm-950 mb-1">
              <Scale className="w-4 h-4 text-bronze-600" />
              {isAr ? "النزاهة العلمية والتحقق المستقل" : "Scientific Integrity & Independent Validation"}
            </div>
            <p className="text-sand-900 text-xs sm:text-sm">
              {isAr
                ? "اجتاز محرك الفرص 60/60 اختباراً مستقلاً للقيود عبر 5 بذور قابلة للتكرار. يختبر التحقق المستقل الامتثال الصارم للقيود الرياضية (الميزانية، السعة، الحد الأدنى للطلب، المواعيد) ولا يعني التلبية الكاملة بنسبة 100% أو الدقة الشاملة. يختلف نموذج المحرك المعزز (ميزانية صارمة والتزامات محجوزة) عن نموذج MILP السابق ذي الميزانية المرنة."
                : "The Opportunity Compiler passed 60/60 independent raw-SQLite constraint checks across 5 reproducible seeds. Constraint validation verifies mathematical feasibility rules (hard budget, capacity, MOQ, deadlines, commitments) and does not imply 100% order fulfilment or universal accuracy. The enhanced hard-budget compiler uses a distinct formulation from the earlier soft-budget MILP."}
            </p>
          </div>

          <div className="rounded-xl bg-sand-100 border border-sand-300 p-4">
            <div className="flex items-center gap-2 font-semibold text-palm-950 mb-1">
              <AlertCircle className="w-4 h-4 text-bronze-700" />
              {isAr ? "حدود التخزين المؤقت وعدم الالتزام التجاري" : "Public Workspace Persistence & Non-Binding Actions"}
            </div>
            <p className="text-sand-900 text-xs sm:text-sm">
              {isAr
                ? "يعمل العرض العام بدون تسجيل دخول باستخدام قاعدة بيانات SQLite مؤقتة معزولة لكل جلسة داخل الحاوية (/tmp). لا تتكرر التعديلات تلقائياً عبر مثيلات سحابية متزامنة بدون قاعدة بيانات خارجية مدفوعة، ولا تنشئ أي موافقة في مساحة التقييم التزاماً تجارياً فعلياً."
                : "Public evaluation runs with zero login using container-local session-isolated SQLite (/tmp). State persists within a warm serverless container and auto-reseeds cleanly on cold starts, but does not replicate across separate concurrent serverless instances without an external database. Scenario approvals are governance demonstrations and never create real commercial obligations."}
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
