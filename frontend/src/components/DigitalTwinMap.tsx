"use client";

import React, { useEffect, useRef, useState } from "react";
import maplibregl from "maplibre-gl";
import { MapPin, Info } from "lucide-react";
import { useLang } from "@/lib/i18n";

interface DigitalTwinMapProps {
  data: any;
}

export function DigitalTwinMap({ data }: DigitalTwinMapProps) {
  const { lang } = useLang();
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const [selected, setSelected] = useState<any | null>(null);

  useEffect(() => {
    if (!containerRef.current || !data) return;

    const map = new maplibregl.Map({
      container: containerRef.current,
      style: "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
      center: [53.75, 23.38],
      zoom: 7.4,
      attributionControl: false,
    });
    mapRef.current = map;
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");

    map.on("load", () => {
      // Fulfilment straight-line links
      map.addSource("links", {
        type: "geojson",
        data: data.fulfilment_links_geojson,
      });
      map.addLayer({
        id: "fulfilment-lines",
        type: "line",
        source: "links",
        paint: {
          "line-color": "#CCA06B",
          "line-width": 2,
          "line-opacity": 0.72,
          "line-dasharray": [3, 2],
        },
      });

      // Producer nodes
      map.addSource("producers", {
        type: "geojson",
        data: data.producers_geojson,
      });
      map.addLayer({
        id: "producer-circles",
        type: "circle",
        source: "producers",
        paint: {
          "circle-radius": [
            "interpolate",
            ["linear"],
            ["get", "max_total_capacity"],
            60,
            7,
            260,
            13,
          ],
          "circle-color": [
            "case",
            ["!", ["get", "is_available"]],
            "#DC2626",
            ["get", "is_small_producer"],
            "#3D9175",
            "#B48349",
          ],
          "circle-stroke-width": 2,
          "circle-stroke-color": "#FBF8F3",
        },
      });

      map.on("click", "producer-circles", (e) => {
        const feat = e.features?.[0];
        if (feat?.properties) {
          setSelected(feat.properties);
        }
      });

      map.on("mouseenter", "producer-circles", () => {
        map.getCanvas().style.cursor = "pointer";
      });
      map.on("mouseleave", "producer-circles", () => {
        map.getCanvas().style.cursor = "";
      });
    });

    return () => {
      map.remove();
      mapRef.current = null;
    };
  }, [data]);

  return (
    <div className="relative rounded-2xl overflow-hidden border border-charcoal-700 bg-charcoal-900">
      <div ref={containerRef} className="w-full h-[420px]" />

      {/* Legend */}
      <div className="absolute top-3 start-3 bg-charcoal-950/90 border border-charcoal-700 rounded-xl p-3 text-xs text-sand-100 space-y-1.5 backdrop-blur-sm max-w-xs">
        <div className="font-semibold text-bronze-400 flex items-center gap-1.5">
          <MapPin className="w-3.5 h-3.5" />
          {lang === "ar" ? "التوأم الرقمي — منطقة الظفرة" : "Al Dhafra Economic Digital Twin"}
        </div>
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-palm-500 inline-block" />
          <span>{lang === "ar" ? "منتج محلي صغير / أسرة منتجة" : "Small Local Producer / Family Farm"}</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-bronze-500 inline-block" />
          <span>{lang === "ar" ? "مرفق تعبئة تجاري" : "Commercial Packing Facility"}</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-red-600 inline-block" />
          <span>{lang === "ar" ? "غير متاح (تعثر)" : "Unavailable (Disrupted)"}</span>
        </div>
        <div className="pt-1 border-t border-charcoal-800 text-[10px] text-charcoal-300 flex items-start gap-1">
          <Info className="w-3 h-3 shrink-0 mt-0.5 text-bronze-400" />
          <span>
            {lang === "ar"
              ? "إحداثيات المدن حقيقية عامة؛ ملفات المنتجين تجريبية؛ الخطوط مسافات مستقيمة تقديرية."
              : "Public settlement coords; fictional prototype producers; dashed arcs = estimated straight-line (Haversine) distances."}
          </span>
        </div>
      </div>

      {/* Selected Producer Detail Card */}
      {selected && (
        <div className="absolute bottom-3 start-3 end-3 sm:end-auto sm:w-80 bg-charcoal-950/95 border border-bronze-500/50 rounded-xl p-3.5 text-xs text-sand-100 shadow-xl">
          <div className="flex items-start justify-between gap-2">
            <div>
              <div className="font-semibold text-sm text-white">
                {lang === "ar" ? selected.name_ar : selected.name_en}
              </div>
              <div className="text-bronze-400">
                {lang === "ar" ? selected.town_ar : selected.town_en}
              </div>
            </div>
            <button
              type="button"
              onClick={() => setSelected(null)}
              className="text-charcoal-300 hover:text-white text-xs"
            >
              ✕
            </button>
          </div>
          <div className="grid grid-cols-3 gap-2 mt-2.5 pt-2 border-t border-charcoal-800 font-mono">
            <div>
              <div className="text-[10px] text-charcoal-400">Inventory</div>
              <div className="text-sand-100">{selected.total_inventory}</div>
            </div>
            <div>
              <div className="text-[10px] text-charcoal-400">Daily Cap</div>
              <div className="text-sand-100">{selected.total_daily_capacity}/d</div>
            </div>
            <div>
              <div className="text-[10px] text-charcoal-400">Max Cap</div>
              <div className="text-sand-100">{selected.max_total_capacity}</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
