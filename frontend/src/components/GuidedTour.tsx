"use client";

import React, { useEffect } from "react";
import { ChevronLeft, ChevronRight, X, Compass } from "lucide-react";
import { useLang } from "@/lib/i18n";
import type { ExperienceMode } from "@/components/Navbar";

export interface TourStep {
  titleEn: string;
  titleAr: string;
  bodyEn: string;
  bodyAr: string;
  targetMode: ExperienceMode;
}

export const TOUR_STEPS: TourStep[] = [
  {
    titleEn: "1. Discover Liwa",
    titleAr: "1. اكتشف ليوا",
    bodyEn:
      "Visitors explore local Al Dhafra farms, artisans, and family businesses in English or Arabic RTL and scan booth QR codes into their Digital Liwa Passport.",
    bodyAr:
      "يستكشف الزوار مزارع وحرفيي الظفرة باللغتين العربية والإنجليزية ويمسحون رموز QR لإضافة المنتجين إلى جواز ليوا الرقمي.",
    targetMode: "visitor",
  },
  {
    titleEn: "2. Repeat Purchasing Beyond Festivals",
    titleAr: "2. إعادة الطلب بعد المهرجان",
    bodyEn:
      "Consent-based Passport stamps let visitors reconnect with producers after seasonal festivals close and place repeat reference orders directly.",
    bodyAr:
      "تتيح أختام الجواز الرقمي القائمة على الموافقة إعادة التواصل مع المنتجين والطلب منهم على مدار العام بعد انتهاء المواسم.",
    targetMode: "visitor",
  },
  {
    titleEn: "3. Business Copilot",
    titleAr: "3. مساعد الأعمال للمنتجين",
    bodyEn:
      "Producers manage availability toggles, stock, daily capacity, and 14-day demand forecasts with 3 simple controls while keeping full ownership.",
    bodyAr:
      "يدير المنتجون التوفر والمخزون والسعة اليومية والتوقعات لـ 14 يوماً بثلاث أدوات مبسطة مع الاحتفاظ الكامل بملكية أعمالهم.",
    targetMode: "business",
  },
  {
    titleEn: "4. Regional Economic Opportunity Compiler",
    titleAr: "4. محرك الفرص الاقتصادية الإقليمية",
    bodyEn:
      "Here is our flagship 180-unit multi-component procurement scenario — computed live by COIN-OR CBC MILP optimization.",
    bodyAr:
      "هذا هو سيناريو المشتريات متعدد المكونات المعتمد (180 وحدة) المحسوب مباشرة بواسطة محرك التحسين الرياضي COIN-OR CBC.",
    targetMode: "command",
  },
  {
    titleEn: "5. Cooperative Opportunity Uplift (+80%)",
    titleAr: "5. الارتفاع التعاوني (+80%)",
    bodyEn:
      "Compare the strongest single producer (100 units feasible) against cooperative fulfilment (180 units across 6 producers at AED 11,593.74).",
    bodyAr:
      "قارن السعة الفردية القصوى (100 وحدة) بالتلبية التعاونية (180 وحدة عبر 6 منتجين بتكلفة 11,593.74 درهم).",
    targetMode: "command",
  },
  {
    titleEn: "6. Independent Constraint Validation",
    titleAr: "6. التحقق المستقل من القيود",
    bodyEn:
      "An independent validator queries raw SQLite in exact integer fils to verify demand, hard budget, MOQs, deadlines, and shared capacity (0 violations).",
    bodyAr:
      "يتحقق مدقق مستقل مباشرة من قاعدة البيانات بحساب الفلس الصحيح لضمان الميزانية والحد الأدنى للطلب والمواعيد والسعة (0 مخالفات).",
    targetMode: "command",
  },
  {
    titleEn: "7. Supply Network Stress Test (N-1 & N-2)",
    titleAr: "7. اختبار ضغط شبكة الموردين (N-1 و N-2)",
    bodyEn:
      "Scroll down to inspect the Cooperative Resilience Assessment, click Stress Test Loss on any active supplier, and review the mandatory Human Approval gate.",
    bodyAr:
      "مرّر للأسفل لاستعراض تقييم المرونة التعاونية N-1 واختبار تعطل أي مورد نشط وبوابة الموافقة البشرية الإلزامية.",
    targetMode: "command",
  },
  {
    titleEn: "8. Economic Vision & 90-Day Pilot",
    titleAr: "8. الرؤية الاقتصادية والتجربة الميدانية",
    bodyEn:
      "Back on the Overview, review genuine written consultations from Al Dhafra practitioners Ubaid ur Rahman and Abdullah bin Khalid alongside the proposed 90-day pilot.",
    bodyAr:
      "في النظرة العامة، استعرض الاستشارات المكتوبة الحقيقية مع عبيد الرحمن وعبدالله بن خالد وخارطة التجربة الميدانية المقترحة لـ 90 يوماً.",
    targetMode: "overview",
  },
];

interface GuidedTourProps {
  open: boolean;
  stepIndex: number;
  onStepChange: (idx: number) => void;
  onNavigate: (mode: ExperienceMode) => void;
  onClose: () => void;
}

export function GuidedTour({
  open,
  stepIndex,
  onStepChange,
  onNavigate,
  onClose,
}: GuidedTourProps) {
  const { lang } = useLang();
  const isAr = lang === "ar";
  const step = TOUR_STEPS[stepIndex] ?? TOUR_STEPS[0];

  useEffect(() => {
    if (!open) return;
    onNavigate(step.targetMode);
  }, [open, stepIndex, step.targetMode, onNavigate]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        onClose();
        return;
      }
      const target = e.target as HTMLElement | null;
      const tag = target?.tagName;
      if (
        tag === "INPUT" ||
        tag === "TEXTAREA" ||
        tag === "SELECT" ||
        target?.isContentEditable
      ) {
        return;
      }
      if (e.key === "ArrowRight") {
        if (stepIndex < TOUR_STEPS.length - 1) onStepChange(stepIndex + 1);
      }
      if (e.key === "ArrowLeft") {
        if (stepIndex > 0) onStepChange(stepIndex - 1);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, stepIndex, onStepChange, onClose]);

  if (!open) return null;

  const isFirst = stepIndex === 0;
  const isLast = stepIndex === TOUR_STEPS.length - 1;

  return (
    <aside
      role="region"
      aria-label={isAr ? "الجولة التفاعلية الموجهة" : "Guided Product Tour"}
      className="fixed bottom-4 inset-x-3 sm:inset-x-auto sm:end-5 z-50 w-auto sm:w-[400px] rounded-2xl bg-charcoal-950/95 border border-bronze-500/60 text-sand-50 shadow-2xl p-4 sm:p-5 backdrop-blur-md"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2 text-[11px] font-mono uppercase tracking-wider text-bronze-400">
          <Compass className="w-3.5 h-3.5" />
          <span>
            {isAr
              ? `جولة موجهة • ${stepIndex + 1} / ${TOUR_STEPS.length}`
              : `Guided Tour • Step ${stepIndex + 1} of ${TOUR_STEPS.length}`}
          </span>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label={isAr ? "إنهاء الجولة" : "Exit tour"}
          className="p-1 rounded-md text-charcoal-400 hover:text-white hover:bg-charcoal-800"
        >
          <X className="w-4 h-4" />
        </button>
      </div>

      {/* Progress dots */}
      <div className="flex items-center gap-1 mt-2.5">
        {TOUR_STEPS.map((_, idx) => (
          <button
            key={idx}
            type="button"
            aria-label={`Step ${idx + 1}`}
            onClick={() => onStepChange(idx)}
            className={`h-1.5 rounded-full transition-all ${
              idx === stepIndex ? "w-6 bg-bronze-400" : idx < stepIndex ? "w-2.5 bg-palm-500" : "w-2.5 bg-charcoal-700"
            }`}
          />
        ))}
      </div>

      <h3 className="font-display text-xl font-semibold text-white mt-3">
        {isAr ? step.titleAr : step.titleEn}
      </h3>
      <p className="text-xs sm:text-sm text-charcoal-200 mt-1.5 leading-relaxed">
        {isAr ? step.bodyAr : step.bodyEn}
      </p>

      <div className="mt-4 pt-3 border-t border-charcoal-800 flex items-center justify-between gap-2">
        <button
          type="button"
          onClick={onClose}
          className="text-xs text-charcoal-400 hover:text-white"
        >
          {isAr ? "تخطي / إنهاء" : "Skip / Exit"}
        </button>

        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={isFirst}
            onClick={() => onStepChange(Math.max(0, stepIndex - 1))}
            className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-charcoal-900 border border-charcoal-700 text-xs text-sand-100 hover:bg-charcoal-800 disabled:opacity-40"
          >
            <ChevronLeft className="w-3.5 h-3.5 rtl:rotate-180" />
            {isAr ? "السابق" : "Back"}
          </button>

          {isLast ? (
            <button
              type="button"
              onClick={onClose}
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-bronze-600 hover:bg-bronze-500 text-xs font-semibold text-white"
            >
              {isAr ? "إنهاء الجولة" : "Finish Tour"}
            </button>
          ) : (
            <button
              type="button"
              onClick={() => onStepChange(Math.min(TOUR_STEPS.length - 1, stepIndex + 1))}
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-bronze-600 hover:bg-bronze-500 text-xs font-semibold text-white"
            >
              {isAr ? "التالي" : "Next"}
              <ChevronRight className="w-3.5 h-3.5 rtl:rotate-180" />
            </button>
          )}
        </div>
      </div>
    </aside>
  );
}
