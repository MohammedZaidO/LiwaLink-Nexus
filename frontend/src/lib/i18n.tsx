"use client";

import React, { createContext, useContext, useEffect, useState } from "react";

export type Lang = "en" | "ar";

const DICT = {
  en: {
    brand: "LiwaLink Nexus",
    tagline: "Beyond the festival. Beyond the season.",
    navVisitor: "Discover Liwa",
    navBusiness: "Business Copilot",
    navCommand: "Regional Command Center",
    navAgent: "Nexus AI",
    prototypeNotice:
      "Evaluation Workspace — Working Software MVP • Synthetic producer & procurement reference dataset (illustrative commercial scenarios).",
    // Visitor
    visitorHeroTitle: "Turn a Liwa visit into year-round opportunity.",
    visitorHeroSub:
      "Discover Al Dhafra palm farms, productive families, and heritage artisans. Scan a booth QR code to save producers to your Digital Liwa Passport and reorder after returning home.",
    stageFestival: "At Liwa Festival",
    stagePostFestival: "Back Home (Post-Festival)",
    passportTitle: "Digital Liwa Passport",
    passportSub: "Save local producers via QR with opt-in consent. Zero unsolicited marketing.",
    scanQrBtn: "Scan QR & Stamp Passport",
    consentLabel: "Opt-in for seasonal harvest & reorder reminders",
    savedProducers: "Saved Producers",
    repeatOrderBtn: "Reorder Now (Post-Festival)",
    searchPlaceholder: "Search dates, Al Sadu, Sidr honey, off-season tours...",
    searchBtn: "Find",
    budgetLabel: "Max Budget (AED)",
    allCategories: "All",
    dates: "Dates",
    handicrafts: "Handicrafts",
    honey: "Honey",
    coffee_spices: "Gahwa & Spices",
    experiences: "Off-Season Experiences",
    whyRecommended: "Why recommended",
    orderSimulatedBtn: "Place Reference Order",
    offSeasonBadge: "Year-Round / Off-Season",
    // Business Copilot
    bizTitle: "Nexus Business Copilot",
    bizSub: "Practical inventory, cooperative fulfilment, demand forecasts, and next actions for Al Dhafra producers.",
    selectProducer: "Active Producer",
    onboardBtn: "Onboard Business",
    available: "Available for Orders",
    unavailable: "Unavailable",
    nextActionsTitle: "Recommended Next Actions",
    inventoryTitle: "Catalog, Capacity & Margins",
    incomingOrdersTitle: "Incoming & Cooperative Orders",
    forecastTitle: "14-Day Demand Forecast & Scenario Simulator",
    saveInventory: "Save",
    // Command Center
    cmdTitle: "Nexus Regional Command Center",
    cmdSub: "Al Dhafra Regional Economic Opportunity Compiler, COIN-OR CBC cooperative optimization, independent constraint validation, and supply network resilience.",
    tabOptimizer: "Cooperative Optimizer",
    tabTwin: "Regional Digital Twin",
    tabImpact: "Economic Impact",
    tabResearch: "Research & Validation",
    runOptimizer: "Run Cooperative MILP",
    submitConfirmOrder: "Confirm Procurement Scenario",
    simulateDisruption: "Run Supply Network Stress Test",
    approveRevised: "Approve Revised Plan",
    rejectRevised: "Reject Plan",
    // Agent
    agentTitle: "Nexus Intelligence",
    agentSub: "Tool-connected bilingual AI assistant (12 live tools • deterministic zero-cost core)",
    agentPlaceholder: "Ask about products, forecasts, or cooperative allocations...",
    send: "Send",
    confirmDraftOrder: "Confirm Draft Order",
  },
  ar: {
    brand: "ليوا لينك نكسس",
    tagline: "ما بعد المهرجان. ما بعد الموسم.",
    navVisitor: "اكتشف ليوا",
    navBusiness: "مساعد الأعمال",
    navCommand: "مركز القيادة الإقليمي",
    navAgent: "ذكاء نكسس",
    prototypeNotice:
      "مساحة التقييم — منتج برمجي عامل • بيانات مرجعية محاكاة للمنتجين والمشتريات (سيناريوهات تجارية توضيحية).",
    visitorHeroTitle: "حوّل زيارة ليوا إلى فرص اقتصادية مستدامة طوال العام.",
    visitorHeroSub:
      "اكتشف مزارع نخيل الظفرة والأسر المنتجة والحرفيين. امسح رمز QR لحفظ المنتجين في جواز ليوا الرقمي وإعادة الطلب بعد عودتك للمنزل.",
    stageFestival: "في مهرجان ليوا",
    stagePostFestival: "بعد العودة للمنزل (ما بعد المهرجان)",
    passportTitle: "جواز ليوا الرقمي",
    passportSub: "احفظ المنتجين المحليين عبر رمز QR بموافقتك الصريحة. لا رسائل تسويقية غير مرغوب فيها.",
    scanQrBtn: "مسح رمز QR وختم الجواز",
    consentLabel: "أوافق على تذكيرات مواسم الحصاد وإعادة الطلب",
    savedProducers: "المنتجون المحفوظون",
    repeatOrderBtn: "إعادة الطلب الآن (بعد المهرجان)",
    searchPlaceholder: "ابحث عن تمور، سدو، عسل سدر، جولات خارج الموسم...",
    searchBtn: "بحث",
    budgetLabel: "الحد الأقصى للميزانية (درهم)",
    allCategories: "الكل",
    dates: "التمور",
    handicrafts: "الحرف اليدوية",
    honey: "العسل",
    coffee_spices: "القهوة والتوابل",
    experiences: "تجارب خارج الموسم",
    whyRecommended: "سبب التوصية",
    orderSimulatedBtn: "تقديم طلب محاكاة",
    offSeasonBadge: "متاح طوال العام",
    bizTitle: "مساعد نكسس للأعمال",
    bizSub: "إدارة عملية للمخزون والطلبات التعاونية وتوقعات الطلب والخطوات التالية لمنتجي الظفرة.",
    selectProducer: "المنتج النشط",
    onboardBtn: "تسجيل نشاط جديد",
    available: "متاح لاستقبال الطلبات",
    unavailable: "غير متاح حالياً",
    nextActionsTitle: "الخطوات العملية المقترحة",
    inventoryTitle: "الكتالوج والطاقة الإنتاجية وهوامش الربح",
    incomingOrdersTitle: "الطلبات الواردة والتعاونية",
    forecastTitle: "توقعات الطلب لـ ١٤ يوماً ومحاكاة السيناريوهات",
    saveInventory: "حفظ",
    cmdTitle: "مركز القيادة الإقليمي نكسس",
    cmdSub: "التوأم الرقمي الاقتصادي للظفرة، التحسين التعاوني عبر OR-Tools MILP، التعافي الذاتي من التعثر، والتحقق العلمي.",
    tabOptimizer: "التحسين والتعافي من التعثر",
    tabTwin: "التوأم الرقمي الاقتصادي",
    tabImpact: "الأثر المجتمعي",
    tabResearch: "البحث والتحقق العلمي",
    runOptimizer: "تشغيل نموذج OR-Tools MILP",
    submitConfirmOrder: "تقديم وتأكيد طلب المحاكاة",
    simulateDisruption: "محاكاة تعثر هذا المورد",
    approveRevised: "اعتماد الخطة المعدلة",
    rejectRevised: "رفض التعديل",
    agentTitle: "ذكاء نكسس",
    agentSub: "مساعد ذكي ثنائي اللغة متصل بـ ١٢ أداة حية (نواة حتمية مجانية)",
    agentPlaceholder: "اسأل عن المنتجات أو توقعات الطلب أو التوزيع التعاوني...",
    send: "إرسال",
    confirmDraftOrder: "تأكيد مسودة الطلب",
  },
} as const;

type DictKey = keyof typeof DICT.en;

interface LanguageContextValue {
  lang: Lang;
  isRtl: boolean;
  setLang: (l: Lang) => void;
  toggleLang: () => void;
  t: (key: DictKey) => string;
}

const LanguageContext = createContext<LanguageContextValue | null>(null);

export function LanguageProvider({ children }: { children: React.ReactNode }) {
  const [lang, setLang] = useState<Lang>("en");

  useEffect(() => {
    document.documentElement.lang = lang;
    document.documentElement.dir = lang === "ar" ? "rtl" : "ltr";
  }, [lang]);

  const value: LanguageContextValue = {
    lang,
    isRtl: lang === "ar",
    setLang,
    toggleLang: () => setLang((prev) => (prev === "en" ? "ar" : "en")),
    t: (key) => DICT[lang][key],
  };

  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>;
}

export function useLang() {
  const ctx = useContext(LanguageContext);
  if (!ctx) throw new Error("useLang must be used inside LanguageProvider");
  return ctx;
}
