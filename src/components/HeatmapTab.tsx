"use client";

import React, { useEffect, useMemo, useState } from "react";
import { BarChart3, CloudRain, Flame, Sparkles } from "lucide-react";
import { fetchHeatmap } from "@/lib/api";
import type { HeatmapCell, HeatmapResponse, SuburbEfficiencyRow } from "@/lib/types";
import { LineBadge } from "./LineBadge";

function delayHeatColor(val: number, metric: "avg" | "rain" | "prob"): string {
  if (metric === "prob") {
    if (val >= 65) return "bg-rose-600 text-white";
    if (val >= 45) return "bg-rose-400 text-white";
    if (val >= 28) return "bg-amber-300 text-slate-900";
    if (val >= 14) return "bg-emerald-200 text-slate-900";
    return "bg-teal-100 text-teal-900";
  }
  if (val >= 9.0) return "bg-rose-600 text-white";
  if (val >= 6.0) return "bg-rose-400 text-white";
  if (val >= 3.8) return "bg-amber-300 text-slate-900";
  if (val >= 2.0) return "bg-emerald-200 text-slate-900";
  return "bg-teal-100 text-teal-900";
}

export function HeatmapTab() {
  const [dayType, setDayType] = useState<"weekday" | "weekend">("weekday");
  const [metric, setMetric] = useState<"avg" | "rain" | "prob">("avg");
  const [data, setData] = useState<HeatmapResponse | null>(null);
  const [hoveredCell, setHoveredCell] = useState<HeatmapCell | null>(null);
  const [hoveredSuburb, setHoveredSuburb] = useState<SuburbEfficiencyRow | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    fetchHeatmap(dayType)
      .then((res) => {
        if (active) setData(res);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [dayType]);

  const cellMap = useMemo(() => {
    const m = new Map<string, HeatmapCell>();
    for (const c of data?.heatmap_cells ?? []) {
      m.set(`${c.line_code}-${c.hour_of_day}`, c);
    }
    return m;
  }, [data]);

  const lineColors = useMemo(() => {
    const m: Record<string, string> = {};
    for (const l of data?.lines ?? []) {
      m[l.line_code] = l.color_hex;
    }
    return m;
  }, [data]);

  const hours = data?.hours ?? Array.from({ length: 18 }, (_, i) => i + 5);
  const suburbs = data?.suburb_efficiency ?? [];

  // Scatter plot bounds
  const minRent = 500;
  const maxRent = 1120;
  const minCommute = 10;
  const maxCommute = 85;

  return (
    <div className="space-y-6">
      {/* 1. Peak-Hour Line Delay Heatmap */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <Flame className="h-4 w-4 text-rose-500" />
              <h2 className="text-base font-bold text-slate-900">
                Sydney Transit Peak-Hour Delay Heatmap (Gold Mart)
              </h2>
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              Compare every Sydney Trains, Metro &amp; Light Rail line across 05:00–22:00. Hover any cell for P90 tail risk &amp; sample volume.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <div className="inline-flex rounded-xl bg-slate-100 p-1 text-xs">
              {(["weekday", "weekend"] as const).map((dt) => (
                <button
                  key={dt}
                  type="button"
                  onClick={() => setDayType(dt)}
                  className={`rounded-lg px-3 py-1 font-semibold capitalize transition ${
                    dayType === dt
                      ? "bg-white text-slate-900 shadow-xs"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  {dt}
                </button>
              ))}
            </div>

            <div className="inline-flex rounded-xl bg-slate-100 p-1 text-xs">
              {[
                { id: "avg", label: "Avg Delay (m)" },
                { id: "rain", label: "Wet Weather (m)" },
                { id: "prob", label: "Delay >5m (%)" },
              ].map((m) => (
                <button
                  key={m.id}
                  type="button"
                  onClick={() => setMetric(m.id as "avg" | "rain" | "prob")}
                  className={`rounded-lg px-2.5 py-1 font-semibold transition ${
                    metric === m.id
                      ? "bg-teal-600 text-white shadow-xs"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  {m.label}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Live hover inspector bar */}
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-slate-50 border border-slate-200/80 px-3.5 py-2 text-xs">
          {hoveredCell ? (
            <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
              <LineBadge code={hoveredCell.line_code} colorHex={hoveredCell.color_hex} size="sm" />
              <span className="font-bold text-slate-900">{hoveredCell.line_name}</span>
              <span className="font-mono text-slate-600">
                {String(hoveredCell.hour_of_day).padStart(2, "0")}:00 ({hoveredCell.day_type})
              </span>
              <span className="font-mono">
                Avg: <strong className="text-slate-900">{hoveredCell.avg_delay_mins}m</strong>
              </span>
              <span className="font-mono">
                Wet: <strong className="text-rose-600">{hoveredCell.rain_avg_delay_mins}m</strong>
              </span>
              <span className="font-mono">
                P90: <strong>{hoveredCell.p90_delay_mins}m</strong>
              </span>
              <span className="font-mono text-teal-700 font-semibold">
                On-time: {hoveredCell.on_time_rate_pct}%
              </span>
            </div>
          ) : (
            <span className="text-slate-500">
              Hover over any cell below to inspect exact delay minutes, wet-weather penalty, and P90 worst-case tail.
            </span>
          )}
          <div className="flex items-center gap-1.5 text-[10px] font-medium text-slate-500">
            <span>Low</span>
            <span className="h-3 w-4 rounded bg-teal-100" />
            <span className="h-3 w-4 rounded bg-emerald-200" />
            <span className="h-3 w-4 rounded bg-amber-300" />
            <span className="h-3 w-4 rounded bg-rose-400" />
            <span className="h-3 w-4 rounded bg-rose-600" />
            <span>Severe</span>
          </div>
        </div>

        {/* Matrix Grid */}
        <div className="overflow-x-auto">
          <table className="w-full border-separate border-spacing-1 text-center text-[11px]">
            <thead>
              <tr>
                <th className="sticky left-0 z-10 bg-white pr-2 text-left text-xs font-semibold text-slate-600 min-w-[140px]">
                  Line
                </th>
                {hours.map((h) => (
                  <th
                    key={h}
                    className={`font-mono font-semibold py-1 ${
                      dayType === "weekday" && (h === 8 || h === 17)
                        ? "text-rose-600"
                        : "text-slate-500"
                    }`}
                  >
                    {String(h).padStart(2, "0")}h
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {(data?.lines ?? []).map((line) => (
                <tr key={line.line_code}>
                  <td className="sticky left-0 z-10 bg-white pr-2 text-left">
                    <div className="flex items-center gap-2">
                      <LineBadge code={line.line_code} colorHex={line.color_hex} size="xs" />
                      <span className="truncate max-w-[110px] font-medium text-slate-700">
                        {line.mode === "Metro" ? "Metro M1" : line.line_name.replace(" Line", "")}
                      </span>
                    </div>
                  </td>
                  {hours.map((h) => {
                    const cell = cellMap.get(`${line.line_code}-${h}`);
                    const rawVal = cell
                      ? metric === "avg"
                        ? cell.avg_delay_mins
                        : metric === "rain"
                          ? cell.rain_avg_delay_mins
                          : cell.delay_prob_pct
                      : 0;
                    return (
                      <td
                        key={h}
                        onMouseEnter={() => cell && setHoveredCell(cell)}
                        className={`cursor-pointer rounded-md py-1.5 font-mono font-semibold tabular-nums transition hover:scale-105 hover:ring-2 hover:ring-slate-900 ${delayHeatColor(
                          rawVal,
                          metric
                        )}`}
                      >
                        {loading ? "·" : metric === "prob" ? `${Math.round(rawVal)}` : rawVal.toFixed(1)}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* 2. Rent vs Effective Commute Scatter + Value Leaderboard */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Scatter Quadrant */}
        <div className="lg:col-span-7 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-3">
          <div className="flex items-start justify-between gap-2">
            <div>
              <div className="flex items-center gap-2">
                <Sparkles className="h-4 w-4 text-teal-600" />
                <h3 className="text-base font-bold text-slate-900">
                  Rent vs. Delay-Adjusted CBD Commute (56 Suburbs)
                </h3>
              </div>
              <p className="text-xs text-slate-500">
                Bottom-left shaded zone reveals Sydney &ldquo;Hidden Gems&rdquo; (&le;$800/wk 2BR &amp; &le;36 min effective CBD commute).
              </p>
            </div>
            {hoveredSuburb && (
              <div className="rounded-lg border border-teal-200 bg-teal-50 px-2.5 py-1 text-right text-xs">
                <div className="font-bold text-slate-900">
                  {hoveredSuburb.suburb_name} ({hoveredSuburb.primary_line})
                </div>
                <div className="font-mono text-[11px] text-teal-800">
                  ${hoveredSuburb.median_rent_2br_unit}/wk · {hoveredSuburb.cbd_effective_mins}m · {hoveredSuburb.on_time_rate_pct}% on-time
                </div>
              </div>
            )}
          </div>

          <div className="relative w-full overflow-hidden rounded-xl border border-slate-100 bg-slate-50/70 p-2">
            <svg viewBox="0 0 640 360" className="w-full h-auto">
              {/* Hidden Gem quadrant (commute <= 36m, rent <= $800) */}
              {(() => {
                const xGem = 58 + ((36 - minCommute) / (maxCommute - minCommute)) * 555;
                const yGem = 315 - ((800 - minRent) / (maxRent - minRent)) * 285;
                return (
                  <>
                    <rect
                      x={58}
                      y={yGem}
                      width={xGem - 58}
                      height={315 - yGem}
                      fill="rgba(13, 148, 136, 0.09)"
                      stroke="rgba(13, 148, 136, 0.35)"
                      strokeDasharray="4 4"
                      rx={6}
                    />
                    <text
                      x={68}
                      y={yGem + 16}
                      fontSize="10"
                      fontWeight="700"
                      fill="#0F766E"
                    >
                      HIDDEN GEM ZONE (≤$800/wk &amp; ≤36m)
                    </text>
                  </>
                );
              })()}

              {/* Grid lines */}
              {[600, 750, 900, 1050].map((rentTick) => {
                const y = 315 - ((rentTick - minRent) / (maxRent - minRent)) * 285;
                return (
                  <g key={rentTick}>
                    <line x1={58} y1={y} x2={618} y2={y} stroke="#E2E8F0" strokeWidth="1" />
                    <text x={50} y={y + 4} textAnchor="end" fontSize="10" fill="#64748B" className="font-mono">
                      ${rentTick}
                    </text>
                  </g>
                );
              })}

              {[15, 30, 45, 60, 75].map((minTick) => {
                const x = 58 + ((minTick - minCommute) / (maxCommute - minCommute)) * 555;
                return (
                  <g key={minTick}>
                    <line x1={x} y1={28} x2={x} y2={315} stroke="#E2E8F0" strokeWidth="1" />
                    <text x={x} y={333} textAnchor="middle" fontSize="10" fill="#64748B" className="font-mono">
                      {minTick}m
                    </text>
                  </g>
                );
              })}

              {/* Axis labels */}
              <text x={338} y={352} textAnchor="middle" fontSize="11" fontWeight="600" fill="#334155">
                Delay-Adjusted Peak Commute to Sydney CBD (minutes)
              </text>
              <text
                x={14}
                y={175}
                textAnchor="middle"
                fontSize="11"
                fontWeight="600"
                fill="#334155"
                transform="rotate(-90 14 175)"
              >
                2BR Median Rent (AUD/wk)
              </text>

              {/* Suburb dots */}
              {suburbs.map((s) => {
                const cx =
                  58 +
                  (Math.min(maxCommute, Math.max(minCommute, s.cbd_effective_mins)) - minCommute) /
                    (maxCommute - minCommute) *
                    555;
                const cy =
                  315 -
                  (Math.min(maxRent, Math.max(minRent, s.median_rent_2br_unit)) - minRent) /
                    (maxRent - minRent) *
                    285;
                const col = lineColors[s.primary_line] || "#0D9488";
                const isTopGem = s.value_efficiency_score >= 70;
                const isHovered = hoveredSuburb?.suburb_slug === s.suburb_slug;
                return (
                  <g
                    key={s.suburb_slug}
                    onMouseEnter={() => setHoveredSuburb(s)}
                    className="cursor-pointer"
                  >
                    <circle
                      cx={cx}
                      cy={cy}
                      r={isHovered ? 8.5 : isTopGem ? 6.2 : 4.8}
                      fill={col}
                      fillOpacity={isHovered ? 1 : 0.85}
                      stroke={isHovered ? "#0F172A" : "#FFFFFF"}
                      strokeWidth={isHovered ? 2.2 : 1.3}
                    />
                    {(isTopGem || isHovered) && (
                      <text
                        x={cx + 8}
                        y={cy + 3}
                        fontSize="9.5"
                        fontWeight={isHovered ? "700" : "600"}
                        fill="#0F172A"
                      >
                        {s.suburb_name}
                      </text>
                    )}
                  </g>
                );
              })}
            </svg>
          </div>
        </div>

        {/* Best Rent-to-Punctuality Value Rankings */}
        <div className="lg:col-span-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-3">
          <div className="flex items-center gap-2">
            <BarChart3 className="h-4 w-4 text-teal-600" />
            <h3 className="text-base font-bold text-slate-900">
              Top Suburbs by Rent-to-Punctuality Value
            </h3>
          </div>
          <p className="text-xs text-slate-500">
            Ranked by Gold mart composite efficiency (low rent, fast real commute, high on-time reliability).
          </p>

          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-left text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                  <th className="pb-2">Suburb</th>
                  <th className="pb-2">Line</th>
                  <th className="pb-2 text-right">2BR Rent</th>
                  <th className="pb-2 text-right">CBD Real</th>
                  <th className="pb-2 text-right">On-Time</th>
                  <th className="pb-2 text-right">Score</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 tabular-nums">
                {suburbs.slice(0, 10).map((s) => (
                  <tr
                    key={s.suburb_slug}
                    onMouseEnter={() => setHoveredSuburb(s)}
                    className="hover:bg-slate-50 transition"
                  >
                    <td className="py-2 font-semibold text-slate-900">{s.suburb_name}</td>
                    <td className="py-2">
                      <LineBadge code={s.primary_line} colorHex={lineColors[s.primary_line]} size="xs" />
                    </td>
                    <td className="py-2 text-right font-mono">${s.median_rent_2br_unit}</td>
                    <td className="py-2 text-right font-mono">{s.cbd_effective_mins}m</td>
                    <td className="py-2 text-right font-mono font-semibold text-teal-700">
                      {s.on_time_rate_pct}%
                    </td>
                    <td className="py-2 text-right font-mono font-bold text-slate-900">
                      {s.value_efficiency_score}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      {/* 3. Line Reliability & Rain Penalty Leaderboard */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-3">
        <div className="flex items-center gap-2">
          <CloudRain className="h-4 w-4 text-sky-600" />
          <h3 className="text-base font-bold text-slate-900">
            Network Reliability &amp; Wet-Weather Penalty by Line
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-left text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                <th className="pb-2">Transit Line</th>
                <th className="pb-2">Mode</th>
                <th className="pb-2 text-right">On-Time (TfNSW 5m)</th>
                <th className="pb-2 text-right">Peak Avg Delay</th>
                <th className="pb-2 text-right">Rain Peak Delay</th>
                <th className="pb-2 text-right">Rain Penalty</th>
                <th className="pb-2 text-right">Worst Hour</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 tabular-nums">
              {(data?.line_leaderboard ?? []).map((l) => (
                <tr key={l.line_code} className="hover:bg-slate-50">
                  <td className="py-2.5">
                    <div className="flex items-center gap-2">
                      <LineBadge code={l.line_code} colorHex={l.color_hex} size="xs" />
                      <span className="font-semibold text-slate-900">{l.line_name}</span>
                    </div>
                  </td>
                  <td className="py-2.5 text-slate-600">{l.mode}</td>
                  <td className="py-2.5 text-right font-mono font-bold text-teal-700">
                    {l.base_on_time_pct}%
                  </td>
                  <td className="py-2.5 text-right font-mono">{l.avg_peak_delay_mins}m</td>
                  <td className="py-2.5 text-right font-mono text-rose-600 font-semibold">
                    {l.rain_peak_delay_mins}m
                  </td>
                  <td className="py-2.5 text-right font-mono text-amber-700">
                    +{l.rain_penalty_mins}m
                  </td>
                  <td className="py-2.5 text-right font-mono text-slate-600">
                    {String(l.worst_hour).padStart(2, "0")}:00 ({l.worst_hour_delay_mins}m)
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
