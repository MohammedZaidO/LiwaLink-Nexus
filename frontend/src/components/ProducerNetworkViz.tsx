"use client";

import React from "react";
import { useLang } from "@/lib/i18n";

export function ProducerNetworkViz() {
  const { lang } = useLang();
  const isAr = lang === "ar";

  const producers = [
    { id: "P1", y: 42, label: isAr ? "مزرعة تمور ليوا" : "Heritage Palms", units: "10u" },
    { id: "P2", y: 92, label: isAr ? "تعاونية السدو" : "Sadu Collective", units: "10u" },
    { id: "P3", y: 142, label: isAr ? "تعبئة الظفرة" : "Date Packers", units: "80u" },
    { id: "P4", y: 192, label: isAr ? "منحل مدينة زايد" : "Desert Apiary", units: "36u" },
    { id: "P5", y: 242, label: isAr ? "واحة المزيرعة" : "Oasis Palm Farm", units: "4u" },
    { id: "P6", y: 292, label: isAr ? "بيت قهوة المرفأ" : "Al Mirfa Gahwa", units: "40u" },
  ];

  return (
    <div className="rounded-2xl bg-charcoal-950 border border-charcoal-800 p-4 sm:p-5 text-sand-50 shadow-xl">
      <div className="flex items-center justify-between gap-2 mb-3">
        <div>
          <div className="text-[10px] font-mono uppercase tracking-[0.18em] text-bronze-400">
            {isAr ? "الهندسة التعاونية • سيناريو 180 وحدة المعتمد" : "COOPERATIVE ARCHITECTURE • VERIFIED 180-UNIT SCENARIO"}
          </div>
          <div className="text-sm font-semibold text-white mt-0.5">
            {isAr ? "من 100 وحدة فردياً إلى 180 وحدة تعاونياً (+80%)" : "100 Units Individual → 180 Units Cooperative (+80% Uplift)"}
          </div>
        </div>
        <span className="shrink-0 px-2 py-0.5 rounded-full text-[10px] font-mono bg-palm-900/90 text-emerald-300 border border-palm-700">
          60/60 VALID
        </span>
      </div>

      <div dir="ltr">
      <svg
        viewBox="0 0 560 334"
        role="img"
        aria-label={
          isAr
            ? "مخطط توضيحي يوضح ربط 6 منتجين محليين بمحرك الفرص الاقتصادية لتحقيق 180 وحدة تعاونياً"
            : "Illustrative cooperative network diagram connecting 6 independent producers through the Opportunity Compiler to fulfill 180 units"
        }
        className="w-full h-auto"
      >
        <defs>
          <linearGradient id="goldEdge" x1="0%" y1="0%" x2="100%" y2="0%">
            <stop offset="0%" stopColor="#B48349" stopOpacity="0.45" />
            <stop offset="100%" stopColor="#CCA06B" stopOpacity="0.95" />
          </linearGradient>
        </defs>

        {/* Subtle geometric desert grid */}
        <line x1="210" y1="18" x2="210" y2="316" stroke="#232C29" strokeWidth="1" strokeDasharray="3 5" />
        <line x1="395" y1="18" x2="395" y2="316" stroke="#232C29" strokeWidth="1" strokeDasharray="3 5" />

        {/* Animated cooperative edges from 6 producers to Compiler Core */}
        {producers.map((p, idx) => (
          <g key={p.id}>
            <path
              d={`M 164 ${p.y} C 230 ${p.y}, 240 167, 294 167`}
              fill="none"
              stroke="url(#goldEdge)"
              strokeWidth="1.8"
              className="liwa-flow-line"
              style={{ animationDelay: `${idx * 0.25}s` }}
            />
            <rect
              x="8"
              y={p.y - 16}
              width="156"
              height="32"
              rx="8"
              fill="#151A19"
              stroke="#323E3A"
              strokeWidth="1"
            />
            <circle cx="22" cy={p.y} r="4" fill="#CCA06B" className="liwa-node-pulse" />
            <text x="33" y={p.y + 4} fill="#F6EFE4" fontSize="10.5" fontFamily="sans-serif" textAnchor="start">
              {p.label}
            </text>
            <text x="155" y={p.y + 4} fill="#CCA06B" fontSize="10" fontFamily="monospace" textAnchor="end">
              {p.units}
            </text>
          </g>
        ))}

        {/* Edge from Compiler Core to Commercial Buyer Outcome */}
        <path
          d="M 382 167 L 430 167"
          fill="none"
          stroke="#3D9175"
          strokeWidth="2.5"
          className="liwa-flow-line"
        />

        {/* Opportunity Compiler Core Node */}
        <rect
          x="294"
          y="108"
          width="88"
          height="118"
          rx="14"
          fill="#14352A"
          stroke="#CCA06B"
          strokeWidth="1.6"
        />
        <text x="338" y="138" fill="#CCA06B" fontSize="9.5" fontFamily="monospace" textAnchor="middle">
          MILP + CBC
        </text>
        <text x="338" y="160" fill="#FFFFFF" fontSize="11.5" fontWeight="600" fontFamily="sans-serif" textAnchor="middle">
          Opportunity
        </text>
        <text x="338" y="176" fill="#FFFFFF" fontSize="11.5" fontWeight="600" fontFamily="sans-serif" textAnchor="middle">
          Compiler
        </text>
        <text x="338" y="200" fill="#A8B7B1" fontSize="9" fontFamily="monospace" textAnchor="middle">
          1.50 ms p50
        </text>
        <text x="338" y="214" fill="#6EE7B7" fontSize="9" fontFamily="monospace" textAnchor="middle">
          N-1 Checked
        </text>

        {/* Commercial Order Outcome Card */}
        <rect
          x="430"
          y="82"
          width="122"
          height="170"
          rx="14"
          fill="#151A19"
          stroke="#3D9175"
          strokeWidth="1.4"
        />
        <text x="491" y="108" fill="#A8B7B1" fontSize="9" fontFamily="monospace" textAnchor="middle">
          COOPERATIVE ORDER
        </text>
        <text x="491" y="142" fill="#FFFFFF" fontSize="28" fontWeight="700" fontFamily="serif" textAnchor="middle">
          180 / 180
        </text>
        <text x="491" y="162" fill="#6EE7B7" fontSize="10.5" fontFamily="monospace" textAnchor="middle">
          +80% UPLIFT
        </text>
        <line x1="446" y1="178" x2="536" y2="178" stroke="#232C29" strokeWidth="1" />
        <text x="491" y="198" fill="#F6EFE4" fontSize="10.5" fontFamily="monospace" textAnchor="middle">
          AED 11,593.74
        </text>
        <text x="491" y="216" fill="#A8B7B1" fontSize="9.5" fontFamily="sans-serif" textAnchor="middle">
          6 Producers • 0 Viol.
        </text>
        <text x="491" y="236" fill="#CCA06B" fontSize="9" fontFamily="monospace" textAnchor="middle">
          Human Approval Gate
        </text>
      </svg>
      </div>

      <p className="mt-2 text-[11px] text-charcoal-400">
        {isAr
          ? "مخطط معماري تعاوني توضيحي (لا يمثل مواقع جغرافية فعلية للموردين) مبني على مخرجات السيناريو المرجعي المعتمد."
          : "Illustrative cooperative network architecture (not real geographic supplier coordinates) reflecting verified reference scenario outputs."}
      </p>
    </div>
  );
}
