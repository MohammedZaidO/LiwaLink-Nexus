"use client";

import React from "react";
import {
  ArrowRight,
  Compass,
  Store,
  Cpu,
  Play,
  BookOpen,
  ShieldCheck,
  CheckCircle2,
  Quote,
  Calendar,
  Info,
  ExternalLink,
} from "lucide-react";
import { useLang } from "@/lib/i18n";
import { ProducerNetworkViz } from "@/components/ProducerNetworkViz";
import { OFFICIAL_VIDEO_URL } from "@/components/VideoShowcaseModal";
import type { ExperienceMode } from "@/components/Navbar";

interface LandingExperienceProps {
  onNavigate: (mode: ExperienceMode) => void;
  onOpenVideo: () => void;
  onStartTour: () => void;
  onOpenAboutData: () => void;
}

export function LandingExperience({
  onNavigate,
  onOpenVideo,
  onStartTour,
  onOpenAboutData,
}: LandingExperienceProps) {
  const { lang } = useLang();
  const isAr = lang === "ar";

  const pillars: {
    id: ExperienceMode;
    tag: string;
    title: string;
    desc: string;
    metric: string;
    icon: React.ReactNode;
  }[] = [
    {
      id: "visitor",
      tag: isAr ? "01 • قناة الزوار والطلب المتكرر" : "01 • VISITOR TO REPEAT DEMAND",
      title: isAr ? "اكتشف ليوا وجواز ليوا الرقمي" : "Discover Liwa & Digital Passport",
      desc: isAr
        ? "استكشاف منتجي الظفرة ومسح رمز QR في المعرض لإعادة الطلب بعد انتهاء الموسم بموافقة كاملة."
        : "Visitors scan booth QR codes into a consent-based Digital Liwa Passport to reconnect and reorder after seasonal festivals close.",
      metric: isAr ? "10 منتجين محليين • ثنائي اللغة" : "10 Reference Producers • EN / AR RTL",
      icon: <Compass className="w-5 h-5 text-bronze-600" />,
    },
    {
      id: "business",
      tag: isAr ? "02 • تشغيل المنتج المستقل" : "02 • PRODUCER OPERATIONS",
      title: isAr ? "مساعد الأعمال (Business Copilot)" : "Business Copilot",
      desc: isAr
        ? "تحديث التوفر والمخزون والسعة اليومية والتوقعات لـ 14 يوماً بثلاث أدوات بسيطة دون تعقيد تقني."
        : "Producers manage availability toggles, stock, daily capacity, and 14-day demand forecasts with minimal onboarding friction.",
      metric: isAr ? "3 عناصر تحكم • ملكية كاملة" : "3 Core Controls • Full Ownership",
      icon: <Store className="w-5 h-5 text-bronze-600" />,
    },
    {
      id: "command",
      tag: isAr ? "03 • الابتكار الرئيسي" : "03 • FLAGSHIP INNOVATION",
      title: isAr ? "مركز القيادة الإقليمي ومحرك الفرص" : "Regional Command Center",
      desc: isAr
        ? "تحسين رياضي عبر COIN-OR CBC يقارن التلبية الفردية بالتعاونية مع تحقق مستقل واختبار مرونة N-1 وموافقة بشرية إلزامية."
        : "Our Opportunity Compiler runs COIN-OR CBC optimization with independent constraint validation, N-1 disruption stress tests, and human approval.",
      metric: isAr ? "+80% ارتفاع تعاوني • 60/60 صالح" : "+80% Flagship Uplift • 60/60 Valid",
      icon: <Cpu className="w-5 h-5 text-bronze-600" />,
    },
  ];

  const evidence = [
    {
      value: "60 / 60",
      label: isAr ? "تحقق مستقل للقيود" : "Independent Validations",
      note: isAr ? "5 بذور × 12 تكويناً (تحقق قيود لا يعني تلبية 100%)" : "5 seeds × 12 configs (feasibility rules, not 100% fulfilment)",
    },
    {
      value: "1.50 ms",
      label: isAr ? "وسيط زمن الحل الرياضي" : "Median Solver Runtime",
      note: isAr ? "محرك COIN-OR CBC بحساب الفلس الصحيح" : "COIN-OR CBC MILP in exact integer fils",
    },
    {
      value: "+80%",
      label: isAr ? "الارتفاع التعاوني الرئيسي" : "Flagship Cooperative Uplift",
      note: isAr ? "100 وحدة فردياً ← 180 تعاونياً (6 منتجين)" : "100 single → 180 cooperative (6 producers, AED 11,593.74)",
    },
    {
      value: "17 / 17",
      label: isAr ? "اختبارات آلية و 36 فحص استجابة" : "Automated Tests & 36/36 RTL",
      note: isAr ? "صفر تجاوز أفقي من 320px إلى 1440px" : "Zero horizontal overflow across 320px–1440px EN & AR",
    },
  ];

  const roadmap = [
    {
      phase: isAr ? "الأيام 1–30" : "Days 1–30",
      title: isAr ? "التأسيس ومعايرة المنتجين" : "Onboarding & Calibration",
      detail: isAr
        ? "إعداد مجموعة أولى من منتجي الظفرة (5–10 منتجين) بواجهات عربية مبسطة ومعايرة تكاليف النقل الفعلية."
        : "Onboard an initial cohort of 5–10 Al Dhafra producers with simplified Arabic controls and calibrate real regional transport rates.",
    },
    {
      phase: isAr ? "الأيام 31–60" : "Days 31–60",
      title: isAr ? "تفعيل المشتريات التعاونية التجريبية" : "Cooperative Procurement Trial",
      detail: isAr
        ? "تشغيل طلبات ضيافة ومؤسسات تجريبية عبر محرك الفرص مع مراجعة بشرية كاملة واختبارات مرونة N-1."
        : "Run structured hospitality and institutional procurement trials through the Opportunity Compiler with human-in-the-loop governance.",
    },
    {
      phase: isAr ? "الأيام 61–90" : "Days 61–90",
      title: isAr ? "التقييم الميداني والاستدامة" : "Evaluation & Scale Readiness",
      detail: isAr
        ? "قياس معدلات إعادة الطلب وموثوقية التسليم الفعلي لتحديد بنية التشغيل الدائمة وقاعدة البيانات الإنتاجية."
        : "Measure actual repeat-order conversion, delivery reliability, and unit economics before committing to permanent managed infrastructure.",
    },
  ];

  return (
    <div className="bg-sand-50 text-palm-950">
      {/* Hero Section */}
      <section className="relative overflow-hidden border-b border-sand-200 bg-gradient-to-b from-sand-100/70 via-sand-50 to-sand-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-10 sm:py-16 lg:py-20">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 lg:gap-10 items-center">
            <div className="lg:col-span-6 space-y-6 liwa-fade-up">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-bronze-100 border border-bronze-400/40 text-[11px] font-mono uppercase tracking-[0.14em] text-sand-950">
                <span>{isAr ? "الذكاء الاقتصادي التعاوني • الظفرة" : "Al Dhafra Regional Cooperative Economic Intelligence"}</span>
              </div>

              <h1 className="font-display text-4xl sm:text-5xl lg:text-6xl font-semibold tracking-tight leading-[1.06] text-palm-950">
                {isAr ? (
                  <>
                    أعمال مستقلة.
                    <br />
                    <span className="text-bronze-700">فرص جماعية.</span>
                  </>
                ) : (
                  <>
                    Independent businesses.
                    <br />
                    <span className="text-bronze-700">Collective opportunities.</span>
                  </>
                )}
              </h1>

              <p className="text-base sm:text-lg text-sand-900 max-w-xl leading-relaxed">
                {isAr
                  ? "ربط المنتجين المحليين بفرص تجارية أكبر، ما بعد المهرجان وما بعد الموسم — دون تسجيل دخول أو تنازل عن ملكية أعمالهم."
                  : "Connecting local producers with larger commercial opportunities, beyond the festival and beyond the season — with zero login required to evaluate."}
              </p>

              {/* Prominent Judge-Accessible CTAs */}
              <div className="flex flex-wrap items-center gap-3 pt-1">
                <button
                  type="button"
                  onClick={() => onNavigate("visitor")}
                  className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-palm-900 hover:bg-palm-800 text-sand-50 font-semibold text-sm shadow-sm transition-colors"
                >
                  <span>{isAr ? "استكشف LiwaLink" : "Explore LiwaLink"}</span>
                  <ArrowRight className="w-4 h-4 rtl:rotate-180" />
                </button>

                <button
                  type="button"
                  onClick={() => onNavigate("command")}
                  className="inline-flex items-center gap-2 px-5 py-3 rounded-xl bg-bronze-600 hover:bg-bronze-700 text-white font-semibold text-sm shadow-sm transition-colors"
                >
                  <Cpu className="w-4 h-4" />
                  <span>{isAr ? "استكشف الذكاء التعاوني" : "Explore Cooperative Intelligence"}</span>
                </button>

                <button
                  type="button"
                  onClick={onOpenVideo}
                  className="inline-flex items-center gap-2 px-4 py-3 rounded-xl bg-white hover:bg-sand-100 border border-sand-300 text-palm-950 font-medium text-sm transition-colors"
                >
                  <Play className="w-4 h-4 text-bronze-600 fill-bronze-600/20" />
                  <span>{isAr ? "شاهد العرض الرسمي" : "Watch Product Showcase"}</span>
                </button>
              </div>

              <div className="flex flex-wrap items-center gap-4 pt-1 text-xs text-sand-700">
                <button
                  type="button"
                  onClick={onStartTour}
                  className="inline-flex items-center gap-1.5 font-semibold text-palm-900 hover:text-bronze-700 underline underline-offset-4"
                >
                  <BookOpen className="w-3.5 h-3.5" />
                  {isAr ? "ابدأ الجولة التفاعلية (8 خطوات)" : "Start Optional 8-Step Guided Tour"}
                </button>
                <a
                  href={OFFICIAL_VIDEO_URL}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 hover:text-palm-950"
                >
                  <ExternalLink className="w-3.5 h-3.5" />
                  <span>{isAr ? "رابط YouTube المباشر" : "Direct YouTube link"}</span>
                </a>
              </div>
            </div>

            <div className="lg:col-span-6 liwa-fade-up">
              <ProducerNetworkViz />
            </div>
          </div>

          {/* Single Concise Opening Workspace Disclosure */}
          <div className="mt-10 rounded-xl bg-white/90 border border-sand-200 px-4 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs text-sand-900">
            <div className="flex items-start sm:items-center gap-2">
              <Info className="w-4 h-4 text-bronze-600 shrink-0 mt-0.5 sm:mt-0" />
              <span>
                {isAr
                  ? "LiwaLink Nexus منتج برمجي عامل. تستخدم مساحة التقييم هذه بيانات مرجعية محاكاة للمنتجين والمشتريات لتوضيح القدرات التشغيلية والسيناريوهات الاقتصادية."
                  : "LiwaLink Nexus is a working software MVP. This evaluation workspace uses a synthetic reference dataset of producer and procurement records for reproducible scenario analysis."}
              </span>
            </div>
            <button
              type="button"
              onClick={onOpenAboutData}
              className="shrink-0 font-semibold text-palm-900 hover:text-bronze-700 underline underline-offset-4 text-start sm:text-end"
            >
              {isAr ? "حول البيانات" : "About Our Data"}
            </button>
          </div>
        </div>
      </section>

      {/* Three Connected Product Experiences */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-12 sm:py-16">
        <div className="max-w-2xl mb-8">
          <div className="text-[11px] font-mono uppercase tracking-[0.18em] text-bronze-700">
            {isAr ? "منظومة متكاملة بدون تسجيل دخول" : "THREE CONNECTED EXPERIENCES • ZERO LOGIN"}
          </div>
          <h2 className="font-display text-3xl sm:text-4xl font-semibold text-palm-950 mt-1">
            {isAr ? "من زيارة المهرجان إلى المشتريات المؤسسية التعاونية" : "From Seasonal Visits to Year-Round Cooperative Procurement"}
          </h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
          {pillars.map((p) => (
            <button
              key={p.id}
              type="button"
              onClick={() => onNavigate(p.id)}
              className="group text-start rounded-2xl bg-white border border-sand-200 hover:border-bronze-500/70 p-6 shadow-sm hover:shadow-md transition-all flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between gap-2 mb-4">
                  <span className="text-[10px] font-mono tracking-wider text-sand-700">{p.tag}</span>
                  <div className="w-9 h-9 rounded-lg bg-sand-100 border border-sand-200 flex items-center justify-center">
                    {p.icon}
                  </div>
                </div>
                <h3 className="font-display text-2xl font-semibold text-palm-950 group-hover:text-bronze-700 transition-colors">
                  {p.title}
                </h3>
                <p className="text-sm text-sand-900 mt-2.5 leading-relaxed">{p.desc}</p>
              </div>

              <div className="mt-5 pt-4 border-t border-sand-100 flex items-center justify-between text-xs">
                <span className="font-mono text-palm-800">{p.metric}</span>
                <span className="inline-flex items-center gap-1 font-semibold text-bronze-700 group-hover:translate-x-0.5 transition-transform">
                  {isAr ? "افتح" : "Open"}
                  <ArrowRight className="w-3.5 h-3.5 rtl:rotate-180" />
                </span>
              </div>
            </button>
          ))}
        </div>
      </section>

      {/* Enterprise Scientific Evidence */}
      <section className="bg-charcoal-950 text-sand-50 border-y border-charcoal-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-12 sm:py-16">
          <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-8">
            <div>
              <div className="text-[11px] font-mono uppercase tracking-[0.18em] text-bronze-400">
                {isAr ? "الأدلة العلمية القابلة للتحقق" : "REPRODUCIBLE SCIENTIFIC EVIDENCE"}
              </div>
              <h2 className="font-display text-3xl sm:text-4xl font-semibold text-white mt-1">
                {isAr ? "تحسين رياضي موثّق — وليس تخميناً لغوياً" : "Verified Mathematical Optimization, Independently Checked"}
              </h2>
            </div>
            <button
              type="button"
              onClick={() => onNavigate("command")}
              className="self-start md:self-auto inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-charcoal-900 hover:bg-charcoal-800 border border-charcoal-700 text-xs font-medium text-bronze-400 transition-colors"
            >
              <ShieldCheck className="w-4 h-4" />
              {isAr ? "اختبر محرك الفرص الآن" : "Inspect Live Opportunity Compiler"}
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {evidence.map((e) => (
              <div key={e.label} className="rounded-xl bg-charcoal-900 border border-charcoal-800 p-5">
                <div className="font-display text-3xl sm:text-4xl font-bold text-bronze-400">{e.value}</div>
                <div className="text-sm font-semibold text-white mt-2">{e.label}</div>
                <p className="text-xs text-charcoal-300 mt-1.5 leading-relaxed">{e.note}</p>
              </div>
            ))}
          </div>

          <p className="mt-5 text-[11px] text-charcoal-400 leading-relaxed">
            {isAr
              ? "ملاحظة منهجية: يختلف نموذج المحرك المعزز (ميزانية صارمة وحجز الالتزامات القائمة) عن نموذج MILP السابق ذي الميزانية المرنة. اجتياز 60/60 يؤكد الامتثال الصارم للقيود في بيانات المرجع ولا يمثّل ادعاءً بالتفوق الشامل أو إيرادات تجارية فعلية."
              : "Methodological disclosure: The enhanced hard-budget compiler (reserving existing commitments) uses a distinct formulation from the prior soft-budget MILP. Passing 60/60 verifies mathematical constraint compliance on reference scenarios rather than universal superiority or realized commercial revenue."}
          </p>
        </div>
      </section>

      {/* Genuine Stakeholder Consultations + Proposed 90-Day Pilot Timeline */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 py-12 sm:py-16 space-y-12">
        <div>
          <div className="text-[11px] font-mono uppercase tracking-[0.18em] text-bronze-700">
            {isAr ? "استشارات مكتوبة حقيقية بموافقة النشر" : "GENUINE WRITTEN STAKEHOLDER CONSULTATIONS (PUBLISHED WITH CONSENT)"}
          </div>
          <h2 className="font-display text-3xl sm:text-4xl font-semibold text-palm-950 mt-1">
            {isAr ? "آراء ممارسين من الظفرة وأبوظبي" : "Practitioner Perspectives from Al Dhafra & Abu Dhabi"}
          </h2>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-5 mt-6">
            <article className="rounded-2xl bg-white border border-sand-200 p-6 shadow-sm">
              <div className="flex items-center justify-between gap-2 mb-3">
                <div>
                  <h3 className="font-display text-2xl font-semibold text-palm-950">Ubaid ur Rahman</h3>
                  <p className="text-xs text-sand-700">
                    {isAr
                      ? "منتج ومشغّل سوق محلي (~7 سنوات خبرة معلنة ذاتياً • الظفرة / ليوا)"
                      : "Agricultural products producer & local market operator (~7 yrs self-reported • Al Dhafra / Liwa)"}
                  </p>
                </div>
                <span className="px-2 py-0.5 rounded-full bg-sand-100 border border-sand-200 text-[10px] font-mono text-sand-900">
                  LL-001
                </span>
              </div>
              <div className="flex gap-2.5 text-sm text-palm-950 leading-relaxed">
                <Quote className="w-4 h-4 text-bronze-500 shrink-0 mt-1" />
                <p>
                  &ldquo;I see potential in this project for local producers and small businesses. A platform that allows producers to display their products, update availability and receive customer orders could improve their visibility and create additional business opportunities.&rdquo;
                </p>
              </div>
            </article>

            <article className="rounded-2xl bg-white border border-sand-200 p-6 shadow-sm">
              <div className="flex items-center justify-between gap-2 mb-3">
                <div>
                  <h3 className="font-display text-2xl font-semibold text-palm-950">Abdullah bin Khalid</h3>
                  <p className="text-xs text-sand-700">
                    {isAr
                      ? "مزارع — عمليات زراعية وإدارة محاصيل وري (~8 سنوات خبرة معلنة ذاتياً • أبوظبي)"
                      : "Farmer — agricultural operations, crop management & irrigation (~8 yrs self-reported • Abu Dhabi)"}
                  </p>
                </div>
                <span className="px-2 py-0.5 rounded-full bg-sand-100 border border-sand-200 text-[10px] font-mono text-sand-900">
                  LL-002
                </span>
              </div>
              <div className="flex gap-2.5 text-sm text-palm-950 leading-relaxed">
                <Quote className="w-4 h-4 text-bronze-500 shrink-0 mt-1" />
                <p>
                  &ldquo;I believe LiwaLink Nexus could provide useful opportunities for local farmers and producers by helping them present their products, connect with customers and manage product availability more effectively.&rdquo;
                </p>
              </div>
            </article>
          </div>

          <p className="mt-3 text-xs text-sand-700">
            {isAr
              ? "التصنيف: استشارات غير رسمية مع أصحاب مصلحة بموافقة خطية على النشر (ليست شراكات تجارية رسمية أو عقوداً موقعة)."
              : "Classification: Informal stakeholder consultations with written publication consent (not formal commercial partnerships or signed contracts)."}
          </p>
        </div>

        {/* Proposed 90-Day Adoption Timeline */}
        <div className="rounded-2xl bg-sand-100/80 border border-sand-200 p-6 sm:p-8">
          <div className="flex items-center gap-2 text-[11px] font-mono uppercase tracking-[0.18em] text-bronze-700">
            <Calendar className="w-3.5 h-3.5" />
            <span>{isAr ? "خارطة طريق مقترحة للتبني الميداني" : "PROPOSED 90-DAY AL DHAFRA PILOT ROADMAP"}</span>
          </div>
          <h3 className="font-display text-2xl sm:text-3xl font-semibold text-palm-950 mt-1">
            {isAr ? "مسار واقعي نحو التشغيل الميداني (مستقبلي مقترح)" : "Structured Path Toward Regional Adoption (Proposed Future Pilot)"}
          </h3>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-6">
            {roadmap.map((step, i) => (
              <div key={step.phase} className="rounded-xl bg-white border border-sand-200 p-5">
                <div className="flex items-center justify-between mb-2">
                  <span className="px-2.5 py-0.5 rounded-full bg-palm-900 text-sand-50 text-[11px] font-mono">
                    {step.phase}
                  </span>
                  <CheckCircle2 className="w-4 h-4 text-bronze-500/70" />
                </div>
                <div className="font-semibold text-palm-950 text-sm">
                  {i + 1}. {step.title}
                </div>
                <p className="text-xs text-sand-900 mt-1.5 leading-relaxed">{step.detail}</p>
              </div>
            ))}
          </div>
        </div>
      </section>
    </div>
  );
}
