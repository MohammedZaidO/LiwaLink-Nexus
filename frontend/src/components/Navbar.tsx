"use client";

import React, { useState } from "react";
import { Compass, Store, Cpu, Sparkles, Languages, RotateCcw } from "lucide-react";
import { useLang } from "@/lib/i18n";
import { api } from "@/lib/api";

export type ExperienceMode = "visitor" | "business" | "command";

interface NavbarProps {
  mode: ExperienceMode;
  onModeChange: (m: ExperienceMode) => void;
  onOpenAgent: () => void;
}

export function Navbar({ mode, onModeChange, onOpenAgent }: NavbarProps) {
  const { lang, toggleLang, t } = useLang();
  const [resetting, setResetting] = useState(false);
  const isDark = mode === "command";

  async function handleResetSession() {
    setResetting(true);
    try {
      await api.resetDemo();
      window.location.reload();
    } catch {
      setResetting(false);
    }
  }

  const tabs: { id: ExperienceMode; label: string; icon: React.ReactNode }[] = [
    { id: "visitor", label: t("navVisitor"), icon: <Compass className="w-4 h-4" /> },
    { id: "business", label: t("navBusiness"), icon: <Store className="w-4 h-4" /> },
    { id: "command", label: t("navCommand"), icon: <Cpu className="w-4 h-4" /> },
  ];

  return (
    <header
      className={`sticky top-0 z-40 border-b transition-colors ${
        isDark
          ? "bg-charcoal-950/95 border-charcoal-800 text-sand-50"
          : "bg-sand-50/95 border-sand-200 text-palm-950"
      } backdrop-blur-md`}
    >
      <div
        className={`text-[11px] text-center py-1 px-3 font-mono tracking-wide border-b ${
          isDark
            ? "bg-charcoal-900 text-bronze-400 border-charcoal-800"
            : "bg-palm-950 text-sand-200 border-palm-900"
        }`}
      >
        {t("prototypeNotice")}
      </div>
      <div className="max-w-7xl mx-auto px-2 sm:px-6 h-16 flex items-center justify-between gap-1.5 sm:gap-3">
        {/* Brand */}
        <button
          type="button"
          onClick={() => onModeChange("visitor")}
          aria-label={t("brand")}
          className="flex items-center gap-2 sm:gap-3 text-start shrink-0"
        >
          <div
            className={`w-8 h-8 sm:w-9 sm:h-9 rounded-lg flex items-center justify-center font-display text-base sm:text-lg font-bold border ${
              isDark
                ? "bg-palm-900 border-bronze-500/40 text-bronze-400"
                : "bg-palm-900 border-palm-800 text-sand-100"
            }`}
          >
            LN
          </div>
          <div className="hidden sm:block">
            <div className="font-display text-xl font-semibold leading-none tracking-tight">
              {t("brand")}
            </div>
            <div
              className={`hidden xl:block text-[11px] mt-0.5 ${
                isDark ? "text-charcoal-300" : "text-sand-700"
              }`}
            >
              {t("tagline")}
            </div>
          </div>
        </button>

        {/* Three Interconnected Experiences */}
        <nav
          aria-label="Primary experiences"
          className={`flex items-center gap-0.5 sm:gap-1 p-0.5 sm:p-1 rounded-xl border ${
            isDark
              ? "bg-charcoal-900 border-charcoal-800"
              : "bg-sand-100 border-sand-200"
          }`}
        >
          {tabs.map((tab) => {
            const active = mode === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                aria-label={tab.label}
                title={tab.label}
                aria-current={active ? "page" : undefined}
                onClick={() => onModeChange(tab.id)}
                className={`flex items-center gap-1.5 px-2 sm:px-3 lg:px-3.5 py-1.5 rounded-lg text-xs sm:text-sm font-medium whitespace-nowrap transition-all ${
                  active
                    ? isDark
                      ? "bg-bronze-600 text-white shadow-sm"
                      : "bg-palm-900 text-sand-50 shadow-sm"
                    : isDark
                    ? "text-charcoal-300 hover:text-white hover:bg-charcoal-800"
                    : "text-palm-900/75 hover:text-palm-950 hover:bg-sand-200/70"
                }`}
              >
                {tab.icon}
                <span className="hidden lg:inline">{tab.label}</span>
              </button>
            );
          })}
        </nav>

        {/* Actions: Nexus AI + Reset + Bilingual RTL Toggle */}
        <div className="flex items-center gap-1 sm:gap-2 shrink-0">
          <button
            type="button"
            onClick={onOpenAgent}
            aria-label={t("navAgent")}
            title={t("navAgent")}
            className={`flex items-center gap-1.5 px-1.5 sm:px-3 py-1.5 rounded-lg text-xs sm:text-sm font-medium border transition-colors ${
              isDark
                ? "bg-palm-900/80 border-palm-700 text-sand-100 hover:bg-palm-800"
                : "bg-bronze-100 border-bronze-400/50 text-sand-950 hover:bg-bronze-400/25"
            }`}
          >
            <Sparkles className="w-4 h-4 text-bronze-600" />
            <span className="hidden sm:inline">{t("navAgent")}</span>
          </button>

          <button
            type="button"
            onClick={handleResetSession}
            disabled={resetting}
            title={lang === "ar" ? "إعادة ضبط مساحة التقييم المعزولة" : "Reset Evaluation Workspace"}
            aria-label={lang === "ar" ? "إعادة ضبط مساحة التقييم" : "Reset Evaluation Workspace"}
            className={`flex items-center gap-1 px-1.5 sm:px-2 py-1.5 rounded-lg text-xs font-medium border transition-colors disabled:opacity-50 ${
              isDark
                ? "bg-charcoal-900 border-charcoal-700 text-charcoal-200 hover:bg-charcoal-800 hover:text-white"
                : "bg-white border-sand-300 text-palm-900 hover:bg-sand-100"
            }`}
          >
            <RotateCcw className={`w-3.5 h-3.5 ${resetting ? "animate-spin" : ""}`} />
            <span className="hidden xl:inline">{lang === "ar" ? "إعادة الضبط" : "Reset"}</span>
          </button>

          <button
            type="button"
            onClick={toggleLang}
            aria-label="Toggle language"
            className={`flex items-center gap-1 sm:gap-1.5 px-2 sm:px-2.5 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
              isDark
                ? "bg-charcoal-900 border-charcoal-700 text-sand-100 hover:bg-charcoal-800"
                : "bg-white border-sand-300 text-palm-950 hover:bg-sand-100"
            }`}
          >
            <Languages className="w-3.5 h-3.5" />
            <span>{lang === "en" ? "العربية" : "EN"}</span>
          </button>
        </div>
      </div>
    </header>
  );
}
