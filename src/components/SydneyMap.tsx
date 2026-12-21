"use client";

import React, { useEffect, useRef } from "react";
import type L from "leaflet";
import type { ScoredSuburb, Workplace } from "@/lib/types";

interface SydneyMapProps {
  suburbs: ScoredSuburb[];
  top5Slugs: Set<string>;
  selectedSlug: string | null;
  workplace: Workplace | null;
  onSelectSuburb: (slug: string) => void;
}

function scoreColor(score: number, withinBudget: boolean, isTop5: boolean): string {
  if (isTop5) return "#0D9488";
  if (!withinBudget) return "#94A3B8";
  if (score >= 72) return "#10B981";
  if (score >= 60) return "#3B82F6";
  return "#F59E0B";
}

export default function SydneyMap({
  suburbs,
  top5Slugs,
  selectedSlug,
  workplace,
  onSelectSuburb,
}: SydneyMapProps) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const mapRef = useRef<L.Map | null>(null);
  const layerGroupRef = useRef<L.LayerGroup | null>(null);
  const leafletRef = useRef<typeof L | null>(null);

  useEffect(() => {
    let mounted = true;
    (async () => {
      const leaflet = await import("leaflet");
      if (!mounted || !containerRef.current || mapRef.current) return;
      leafletRef.current = leaflet;

      const map = leaflet.map(containerRef.current, {
        center: [-33.858, 151.145],
        zoom: 11,
        zoomControl: true,
        scrollWheelZoom: true,
      });

      leaflet
        .tileLayer("https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png", {
          attribution:
            '&copy; <a href="https://www.openstreetmap.org/copyright">OSM</a> &copy; <a href="https://carto.com/attributions">CARTO</a>',
          maxZoom: 18,
        })
        .addTo(map);

      layerGroupRef.current = leaflet.layerGroup().addTo(map);
      mapRef.current = map;
    })();

    return () => {
      mounted = false;
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
        layerGroupRef.current = null;
      }
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    const group = layerGroupRef.current;
    const leaflet = leafletRef.current;
    if (!map || !group || !leaflet) return;

    group.clearLayers();

    // Draw subtle commute lines from Top 5 suburbs to selected workplace
    if (workplace) {
      suburbs
        .filter((s) => top5Slugs.has(s.suburb_slug))
        .forEach((s) => {
          leaflet
            .polyline(
              [
                [s.lat, s.lng],
                [workplace.lat, workplace.lng],
              ],
              {
                color: s.suburb_slug === selectedSlug ? "#0F172A" : s.line_color,
                weight: s.suburb_slug === selectedSlug ? 3.2 : 2,
                opacity: s.suburb_slug === selectedSlug ? 0.85 : 0.42,
                dashArray: "5 6",
              }
            )
            .addTo(group);
        });
    }

    // Draw all 56 suburbs (non-top5 first so top 5 stay on top)
    const ordered = [...suburbs].sort((a, b) => {
      const aTop = top5Slugs.has(a.suburb_slug) ? 1 : 0;
      const bTop = top5Slugs.has(b.suburb_slug) ? 1 : 0;
      return aTop - bTop;
    });

    const top5List = suburbs.filter((s) => top5Slugs.has(s.suburb_slug));

    ordered.forEach((s) => {
      const isTop5 = top5Slugs.has(s.suburb_slug);
      const isSelected = s.suburb_slug === selectedSlug;
      const fill = scoreColor(s.match_score, s.within_budget, isTop5);
      const topIdx = isTop5 ? top5List.findIndex((t) => t.suburb_slug === s.suburb_slug) + 1 : 0;

      const popupHtml = `
        <div style="min-width:210px;font-family:var(--font-sans);">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:6px;">
            <div>
              <div style="font-weight:700;font-size:14px;color:#0F172A;">${s.suburb_name} <span style="font-weight:500;color:#64748B;font-size:11px;">${s.postcode}</span></div>
              <div style="font-size:11px;color:#64748B;">${s.nearest_station}</div>
            </div>
            <span style="background:${s.line_color};color:#fff;font-weight:700;font-size:11px;padding:2px 7px;border-radius:6px;">${s.primary_line}</span>
          </div>
          <div style="display:grid;grid-template-columns:1fr 1fr;gap:6px;background:#F8FAFC;border-radius:8px;padding:7px;font-size:11px;">
            <div>
              <div style="color:#64748B;">Median Rent</div>
              <div style="font-weight:700;color:#0F172A;">$${s.weekly_rent_aud}/wk</div>
            </div>
            <div>
              <div style="color:#64748B;">Real Commute</div>
              <div style="font-weight:700;color:#0F172A;">${s.effective_commute_mins} min <span style="color:#E11D48;font-weight:600;">(+${s.predicted_delay_mins}m)</span></div>
            </div>
            <div>
              <div style="color:#64748B;">On-Time Rate</div>
              <div style="font-weight:700;color:#0D9488;">${s.on_time_rate_pct}%</div>
            </div>
            <div>
              <div style="color:#64748B;">Match Score</div>
              <div style="font-weight:700;color:#0F172A;">${s.match_score}/100</div>
            </div>
          </div>
        </div>
      `;

      if (isTop5) {
        const icon = leaflet.divIcon({
          className: "",
          iconSize: [30, 30],
          iconAnchor: [15, 15],
          html: `
            <div style="
              width:30px;height:30px;border-radius:9999px;
              background:${isSelected ? "#0F172A" : "#0D9488"};
              color:#FFFFFF;font-weight:800;font-size:12px;
              display:flex;align-items:center;justify-content:center;
              border:2.5px solid #FFFFFF;
              box-shadow:0 4px 12px rgba(15,23,42,0.32);
              cursor:pointer;
              transform:${isSelected ? "scale(1.18)" : "scale(1)"};
              transition:transform 0.15s ease;
            ">#${topIdx}</div>
          `,
        });
        const marker = leaflet.marker([s.lat, s.lng], { icon }).addTo(group);
        marker.bindPopup(popupHtml);
        marker.on("click", () => onSelectSuburb(s.suburb_slug));
      } else {
        const circle = leaflet
          .circleMarker([s.lat, s.lng], {
            radius: isSelected ? 10 : 6.5,
            fillColor: fill,
            color: isSelected ? "#0F172A" : "#FFFFFF",
            weight: isSelected ? 2.5 : 1.5,
            opacity: 1,
            fillOpacity: s.within_budget ? 0.85 : 0.45,
          })
          .addTo(group);
        circle.bindPopup(popupHtml);
        circle.on("click", () => onSelectSuburb(s.suburb_slug));
      }
    });

    // Draw Workplace Hub marker
    if (workplace) {
      const hubIcon = leaflet.divIcon({
        className: "",
        iconSize: [36, 36],
        iconAnchor: [18, 18],
        html: `
          <div class="sydney-hub-pulse" style="
            width:34px;height:34px;border-radius:10px;
            background:#0F172A;color:#FFFFFF;
            display:flex;align-items:center;justify-content:center;
            font-size:13px;font-weight:800;border:2.5px solid #FFFFFF;
          ">HUB</div>
        `,
      });
      leaflet
        .marker([workplace.lat, workplace.lng], { icon: hubIcon, zIndexOffset: 500 })
        .bindPopup(
          `<div style="font-size:12px;"><strong style="color:#0F172A;">${workplace.workplace_name}</strong><br/><span style="color:#64748B;">${workplace.hub_station}</span></div>`
        )
        .addTo(group);
    }
  }, [suburbs, top5Slugs, selectedSlug, workplace, onSelectSuburb]);

  // Smooth pan when selected suburb changes
  useEffect(() => {
    const map = mapRef.current;
    if (!map || !selectedSlug) return;
    const match = suburbs.find((s) => s.suburb_slug === selectedSlug);
    if (match) {
      map.panTo([match.lat, match.lng], { animate: true, duration: 0.45 });
    }
  }, [selectedSlug, suburbs]);

  return (
    <div className="relative h-[430px] lg:h-[470px] w-full overflow-hidden rounded-2xl border border-slate-200 bg-slate-100 shadow-xs">
      <div ref={containerRef} className="h-full w-full" />
      <div className="pointer-events-none absolute bottom-3 left-3 z-[400] flex flex-wrap items-center gap-2 rounded-xl border border-slate-200/90 bg-white/95 px-3 py-1.5 text-[11px] font-medium text-slate-700 shadow-sm backdrop-blur">
        <span className="inline-flex items-center gap-1.5">
          <span className="h-3 w-3 rounded-full bg-teal-600 ring-2 ring-white shadow-xs" />
          Top 5 Pick
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" />
          Strong Fit
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-blue-500" />
          In Budget
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2.5 w-2.5 rounded-full bg-slate-400" />
          Over Budget
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="inline-block rounded bg-slate-900 px-1 text-[9px] font-bold text-white">HUB</span>
          Workplace
        </span>
      </div>
    </div>
  );
}
