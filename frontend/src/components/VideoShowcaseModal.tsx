"use client";

import React, { useEffect, useState } from "react";
import { X, Play, ExternalLink, Film } from "lucide-react";
import { useLang } from "@/lib/i18n";

export const OFFICIAL_VIDEO_ID = "B4RBXH9zdKA";
export const OFFICIAL_VIDEO_URL = `https://youtu.be/${OFFICIAL_VIDEO_ID}`;
export const HISTORICAL_VIDEO_URL = "https://youtu.be/VkwoJ_pDQF4";

interface VideoShowcaseModalProps {
  open: boolean;
  onClose: () => void;
}

export function VideoShowcaseModal({ open, onClose }: VideoShowcaseModalProps) {
  const { lang } = useLang();
  const isAr = lang === "ar";
  const [embedLoaded, setEmbedLoaded] = useState(false);

  useEffect(() => {
    if (!open) {
      setEmbedLoaded(false);
      return;
    }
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
      aria-labelledby="showcase-modal-title"
      className="fixed inset-0 z-50 flex items-start sm:items-center justify-center overflow-y-auto p-3 sm:p-6 bg-charcoal-950/85 backdrop-blur-sm"
      onClick={onClose}
    >
      <div
        className="w-full max-w-4xl max-h-[92vh] overflow-y-auto my-auto rounded-2xl bg-charcoal-900 border border-charcoal-700 text-sand-50 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between px-4 sm:px-6 py-4 border-b border-charcoal-800">
          <div className="flex items-center gap-2.5">
            <Film className="w-5 h-5 text-bronze-400 shrink-0" />
            <div>
              <h2 id="showcase-modal-title" className="font-display text-xl sm:text-2xl font-semibold text-white">
                {isAr ? "العرض الرسمي لمنتج LiwaLink Nexus" : "LiwaLink Nexus — Official Product Showcase"}
              </h2>
              <p className="text-xs text-charcoal-300">
                {isAr
                  ? "جولة تفاعلية لمدة ~3 دقائق في الإصدار المعتمد (v1.2.0) • بدون تشغيل تلقائي للصوت"
                  : "~3-minute live walkthrough of the verified platform • Click-to-load (no audio autoplay)"}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label={isAr ? "إغلاق" : "Close showcase"}
            className="p-2 rounded-lg text-charcoal-300 hover:text-white hover:bg-charcoal-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="relative aspect-video bg-charcoal-950">
          {embedLoaded ? (
            <iframe
              className="w-full h-full"
              src={`https://www.youtube-nocookie.com/embed/${OFFICIAL_VIDEO_ID}?rel=0`}
              title="LiwaLink Nexus Official Product Showcase"
              allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowFullScreen
              loading="lazy"
            />
          ) : (
            <div className="absolute inset-0 flex flex-col items-center justify-center p-6 text-center bg-gradient-to-br from-charcoal-950 via-palm-950/90 to-charcoal-900">
              <div className="text-[11px] font-mono uppercase tracking-[0.2em] text-bronze-400 mb-3">
                {isAr ? "الظفرة • هاكاثون تطوير النسخة 2" : "AL DHAFRA • TATWEER HACKATHON EDITION 2"}
              </div>
              <div className="font-display text-3xl sm:text-5xl font-semibold text-sand-50 max-w-2xl">
                {isAr ? "أعمال مستقلة. فرص جماعية." : "Independent businesses. Collective opportunities."}
              </div>
              <p className="text-xs sm:text-sm text-charcoal-300 mt-3 max-w-xl">
                {isAr
                  ? "اكتشف ليوا، مساعد الأعمال، ومحرك الفرص الاقتصادية الإقليمية مع التحقق المستقل وتحليل مرونة N-1."
                  : "Discover Liwa, Business Copilot, and the Regional Economic Opportunity Compiler with 60/60 independent validation and N-1 resilience."}
              </p>
              <button
                type="button"
                onClick={() => setEmbedLoaded(true)}
                className="mt-6 inline-flex items-center gap-2.5 px-6 py-3 rounded-xl bg-bronze-600 hover:bg-bronze-500 text-white font-semibold text-sm shadow-lg transition-colors"
              >
                <Play className="w-4 h-4 fill-current" />
                {isAr ? "تشغيل العرض الرسمي" : "Load Official Showcase Video"}
              </button>
              <p className="mt-3 text-[11px] text-charcoal-400">
                {isAr
                  ? "تستخدم سيناريوهات المشتريات المعروضة بيانات مرجعية محاكاة للتقييم القابل للتكرار."
                  : "Procurement scenarios shown use synthetic commercial reference data for reproducible evaluation."}
              </p>
            </div>
          )}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-3 px-4 sm:px-6 py-3.5 bg-charcoal-950/70 border-t border-charcoal-800 text-xs">
          <a
            href={OFFICIAL_VIDEO_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 text-bronze-400 hover:text-bronze-300 font-medium"
          >
            <ExternalLink className="w-3.5 h-3.5" />
            {isAr ? "فتح على YouTube مباشرة" : "Open directly on YouTube (youtu.be/B4RBXH9zdKA)"}
          </a>
          <a
            href={HISTORICAL_VIDEO_URL}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 text-charcoal-400 hover:text-charcoal-200"
          >
            <ExternalLink className="w-3 h-3" />
            {isAr ? "فيديو المرحلة الثالثة التاريخي" : "Historical Milestone 3 walkthrough"}
          </a>
        </div>
      </div>
    </div>
  );
}
