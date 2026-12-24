"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import type L from "leaflet";
import { Layers, Maximize2 } from "lucide-react";
import type { ScoredSuburb, Workplace } from "@/lib/types";

interface SydneyMapProps {
  suburbs: ScoredSuburb[];
  top5Slugs: Set<string>;
  selectedSlug: string | null;
  workplace: Workplace | null;
  onSelectSuburb: (slug: string) => void;
}

type BasemapMode = "clean" | "dark" | "streets";

const BASEMAPS: Record<
  BasemapMode,
  { label: string; tiles: { url: string; attribution: string; maxZoom: number; className?: string }[] }
> = {
  clean: {
    label: "Clean",
    tiles: [
      {
        url: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Base/MapServer/tile/{z}/{y}/{x}",
        attribution: "Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ",
        maxZoom: 16,
      },
      {
        url: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Light_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
        attribution: "",
        maxZoom: 16,
      },
    ],
  },
  dark: {
    label: "Dark",
    tiles: [
      {
        url: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}",
        attribution: "Tiles &copy; Esri &mdash; Esri, DeLorme, NAVTEQ",
        maxZoom: 16,
      },
      {
        url: "https://server.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}",
        attribution: "",
        maxZoom: 16,
      },
    ],
  },
  streets: {
    label: "Streets",
    tiles: [
      {
        url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
        maxZoom: 19,
        className: "sydney-osm-soft",
      },
    ],
  },
};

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
  const tileGroupRef = useRef<L.LayerGroup | null>(null);
  const markerGroupRef = useRef<L.LayerGroup | null>(null);
  const leafletRef = useRef<typeof L | null>(null);
  const lastWorkplaceIdRef = useRef<string | null>(null);

  const [basemap, setBasemap] = useState<BasemapMode>("clean");

  const fitToActiveFocus = useCallback(() => {
    const map = mapRef.current;
    const leaflet = leafletRef.current;
    if (!map || !leaflet) return;

    const points: [number, number][] = [];
    if (workplace) points.push([workplace.lat, workplace.lng]);
    suburbs
      .filter((s) => top5Slugs.has(s.suburb_slug))
      .forEach((s) => points.push([s.lat, s.lng]));

    if (points.length >= 2) {
      const bounds = leaflet.latLngBounds(points);
      map.fitBounds(bounds, { padding: [54, 54], maxZoom: 13, animate: true, duration: 0.5 });
    } else if (points.length === 1) {
      map.setView(points[0], 12, { animate: true });
    }
  }, [suburbs, top5Slugs, workplace]);

  // Initialize Leaflet map once
  useEffect(() => {
    let mounted = true;
    (async () => {
      const leaflet = await import("leaflet");
      if (!mounted || !containerRef.current || mapRef.current) return;
      leafletRef.current = leaflet;

      const map = leaflet.map(containerRef.current, {
        center: [-33.855, 151.115],
        zoom: 11,
        zoomControl: true,
        scrollWheelZoom: true,
      });

      tileGroupRef.current = leaflet.layerGroup().addTo(map);
      markerGroupRef.current = leaflet.layerGroup().addTo(map);
      mapRef.current = map;

      // Trigger initial basemap render
      BASEMAPS.clean.tiles.forEach((t) => {
        leaflet
          .tileLayer(t.url, {
            attribution: t.attribution,
            maxZoom: t.maxZoom,
            className: t.className,
          })
          .addTo(tileGroupRef.current!);
      });
    })();

    return () => {
      mounted = false;
      if (mapRef.current) {
        mapRef.current.remove();
        mapRef.current = null;
        tileGroupRef.current = null;
        markerGroupRef.current = null;
      }
    };
  }, []);

  // Swap basemap tiles cleanly when user toggles Clean / Dark / Streets
  useEffect(() => {
    const group = tileGroupRef.current;
    const leaflet = leafletRef.current;
    if (!group || !leaflet) return;

    group.clearLayers();
    BASEMAPS[basemap].tiles.forEach((t) => {
      leaflet
        .tileLayer(t.url, {
          attribution: t.attribution,
          maxZoom: t.maxZoom,
          className: t.className,
        })
        .addTo(group);
    });
  }, [basemap]);

  // Render commute lines, suburb markers, Top 5 labeled pills, and workplace HUB
  useEffect(() => {
    const map = mapRef.current;
    const group = markerGroupRef.current;
    const leaflet = leafletRef.current;
    if (!map || !group || !leaflet) return;

    group.clearLayers();
    const isDark = basemap === "dark";

    // Draw high-contrast commute corridors from Top 5 suburbs to selected workplace
    if (workplace) {
      suburbs
        .filter((s) => top5Slugs.has(s.suburb_slug))
        .forEach((s) => {
          const isSel = s.suburb_slug === selectedSlug;
          // Halo line for legibility on any basemap
          leaflet
            .polyline(
              [
                [s.lat, s.lng],
                [workplace.lat, workplace.lng],
              ],
              {
                color: isDark ? "#0F172A" : "#FFFFFF",
                weight: isSel ? 6 : 4,
                opacity: 0.75,
              }
            )
            .addTo(group);
          leaflet
            .polyline(
              [
                [s.lat, s.lng],
                [workplace.lat, workplace.lng],
              ],
              {
                color: isSel ? (isDark ? "#2DD4BF" : "#0F172A") : s.line_color,
                weight: isSel ? 3.2 : 2.2,
                opacity: isSel ? 0.95 : 0.75,
                dashArray: isSel ? undefined : "6 6",
              }
            )
            .addTo(group);
        });
    }

    // Draw non-top5 first so Top 5 pills stay cleanly on top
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
        <div style="min-width:215px;font-family:var(--font-sans);">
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
        const bg = isSelected ? "#0F172A" : "#0D9488";
        const pillBg = isSelected ? "#0F172A" : isDark ? "rgba(15,23,42,0.92)" : "rgba(255,255,255,0.96)";
        const pillText = isSelected ? "#FFFFFF" : isDark ? "#F8FAFC" : "#0F172A";
        const pillBorder = isSelected ? "#2DD4BF" : isDark ? "#334155" : "#CBD5E1";

        const icon = leaflet.divIcon({
          className: "",
          iconSize: [28, 28],
          iconAnchor: [14, 14],
          html: `
            <div style="position:relative;display:inline-flex;align-items:center;cursor:pointer;">
              <div style="
                width:28px;height:28px;border-radius:9999px;
                background:${bg};color:#FFFFFF;font-weight:800;font-size:11px;
                display:flex;align-items:center;justify-content:center;
                border:2.5px solid #FFFFFF;
                box-shadow:0 4px 12px rgba(15,23,42,0.35);
                transform:${isSelected ? "scale(1.12)" : "scale(1)"};
                transition:transform 0.15s ease;
              ">#${topIdx}</div>
              <span style="
                position:absolute;left:32px;white-space:nowrap;
                background:${pillBg};color:${pillText};
                border:1px solid ${pillBorder};
                border-radius:6px;padding:1.5px 6px;
                font-size:11px;font-weight:700;
                box-shadow:0 2px 6px rgba(15,23,42,0.18);
                pointer-events:none;
              ">${s.suburb_name}</span>
            </div>
          `,
        });
        const marker = leaflet.marker([s.lat, s.lng], { icon, zIndexOffset: isSelected ? 450 : 300 }).addTo(group);
        marker.bindPopup(popupHtml);
        marker.on("click", () => onSelectSuburb(s.suburb_slug));
      } else {
        const circle = leaflet
          .circleMarker([s.lat, s.lng], {
            radius: isSelected ? 9.5 : 6,
            fillColor: fill,
            color: isSelected ? (isDark ? "#2DD4BF" : "#0F172A") : isDark ? "#0F172A" : "#FFFFFF",
            weight: isSelected ? 2.5 : 1.75,
            opacity: 1,
            fillOpacity: s.within_budget ? 0.92 : 0.5,
          })
          .addTo(group);
        circle.bindTooltip(
          `<strong>${s.suburb_name}</strong> (${s.primary_line}) · $${s.weekly_rent_aud}/wk · ${s.effective_commute_mins}m`,
          { direction: "top", offset: [0, -6] }
        );
        circle.bindPopup(popupHtml);
        circle.on("click", () => onSelectSuburb(s.suburb_slug));
      }
    });

    // Draw Workplace Hub marker with short label pill
    if (workplace) {
      const shortName = workplace.workplace_name.split(" (")[0];
      const hubIcon = leaflet.divIcon({
        className: "",
        iconSize: [36, 36],
        iconAnchor: [18, 18],
        html: `
          <div style="position:relative;display:inline-flex;flex-direction:column;align-items:center;">
            <div class="sydney-hub-pulse" style="
              width:34px;height:34px;border-radius:10px;
              background:#0F172A;color:#FFFFFF;
              display:flex;align-items:center;justify-content:center;
              font-size:11px;font-weight:800;border:2.5px solid #2DD4BF;
              box-shadow:0 6px 16px rgba(15,23,42,0.4);
            ">HUB</div>
            <span style="
              margin-top:3px;white-space:nowrap;
              background:#0F172A;color:#2DD4BF;
              border-radius:5px;padding:1px 6px;
              font-size:10px;font-weight:800;
              box-shadow:0 2px 6px rgba(15,23,42,0.3);
            ">${shortName}</span>
          </div>
        `,
      });
      leaflet
        .marker([workplace.lat, workplace.lng], { icon: hubIcon, zIndexOffset: 600 })
        .bindPopup(
          `<div style="font-size:12px;"><strong style="color:#0F172A;">${workplace.workplace_name}</strong><br/><span style="color:#64748B;">${workplace.hub_station}</span></div>`
        )
        .addTo(group);
    }

    // Auto-fit map when the workplace destination changes (e.g. searching Cabramatta or Liverpool)
    if (workplace && workplace.workplace_id !== lastWorkplaceIdRef.current && top5List.length > 0) {
      lastWorkplaceIdRef.current = workplace.workplace_id;
      const pts: [number, number][] = [[workplace.lat, workplace.lng]];
      top5List.forEach((s) => pts.push([s.lat, s.lng]));
      map.fitBounds(leaflet.latLngBounds(pts), { padding: [54, 54], maxZoom: 13, animate: true, duration: 0.45 });
    }
  }, [suburbs, top5Slugs, selectedSlug, workplace, basemap, onSelectSuburb]);

  const isDark = basemap === "dark";

  return (
    <div className="relative h-[450px] lg:h-[500px] w-full overflow-hidden rounded-2xl border border-slate-200 bg-slate-100 shadow-xs">
      <div ref={containerRef} className="h-full w-full" />

      {/* Top-Right Basemap Switcher & Reset View Controls */}
      <div className="absolute right-3 top-3 z-[400] flex items-center gap-1.5">
        <div
          className={`inline-flex items-center gap-0.5 rounded-xl border p-1 text-[11px] font-semibold shadow-sm backdrop-blur ${
            isDark
              ? "border-slate-700 bg-slate-900/90 text-slate-200"
              : "border-slate-200/90 bg-white/95 text-slate-700"
          }`}
        >
          <Layers className="mx-1 h-3.5 w-3.5 text-teal-600" />
          {(["clean", "dark", "streets"] as BasemapMode[]).map((mode) => (
            <button
              key={mode}
              type="button"
              onClick={() => setBasemap(mode)}
              className={`rounded-lg px-2 py-1 transition ${
                basemap === mode
                  ? "bg-teal-600 text-white shadow-xs"
                  : isDark
                    ? "text-slate-300 hover:bg-slate-800"
                    : "text-slate-600 hover:bg-slate-100"
              }`}
            >
              {BASEMAPS[mode].label}
            </button>
          ))}
        </div>

        <button
          type="button"
          onClick={fitToActiveFocus}
          title="Fit workplace & Top 5 suburbs"
          className={`inline-flex items-center gap-1 rounded-xl border px-2.5 py-1.5 text-[11px] font-semibold shadow-sm backdrop-blur transition ${
            isDark
              ? "border-slate-700 bg-slate-900/90 text-slate-200 hover:bg-slate-800"
              : "border-slate-200/90 bg-white/95 text-slate-700 hover:bg-slate-50"
          }`}
        >
          <Maximize2 className="h-3.5 w-3.5" />
          Fit View
        </button>
      </div>

      {/* Bottom-Left Theme-Aware Legend */}
      <div
        className={`pointer-events-none absolute bottom-3 left-3 z-[400] flex flex-wrap items-center gap-2.5 rounded-xl border px-3 py-1.5 text-[11px] font-medium shadow-sm backdrop-blur ${
          isDark
            ? "border-slate-700 bg-slate-900/90 text-slate-200"
            : "border-slate-200/90 bg-white/95 text-slate-700"
        }`}
      >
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
          <span className="inline-block rounded border border-teal-400 bg-slate-900 px-1 text-[9px] font-bold text-white">
            HUB
          </span>
          Workplace
        </span>
      </div>
    </div>
  );
}
