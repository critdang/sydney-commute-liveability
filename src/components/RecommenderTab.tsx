"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import dynamic from "next/dynamic";
import {
  ChevronDown,
  CloudRain,
  Clock,
  DollarSign,
  MapPin,
  RotateCcw,
  ShieldCheck,
  SlidersHorizontal,
  Sparkles,
  TrainFront,
  TrendingUp,
} from "lucide-react";
import { fetchRecommendations } from "@/lib/api";
import type { RecommendResponse, ScoredSuburb, Workplace } from "@/lib/types";
import { LineBadge } from "./LineBadge";
import { ShapWaterfall } from "./ShapWaterfall";
import { WorkplaceSearchCombobox } from "./WorkplaceSearchCombobox";

const PRIORITY_PRESETS = [
  { id: "balanced", label: "Balanced (All)", short: "All equal", w: [25, 25, 25, 25] as const },
  { id: "budget", label: "Save Money", short: "Budget first", w: [45, 25, 15, 15] as const },
  { id: "commute", label: "Fastest Commute", short: "Speed first", w: [20, 45, 20, 15] as const },
  { id: "reliability", label: "Most Reliable", short: "On-time first", w: [15, 25, 45, 15] as const },
  { id: "liveability", label: "Best Lifestyle", short: "Liveability first", w: [15, 20, 20, 45] as const },
];

const SydneyMap = dynamic(() => import("./SydneyMap"), {
  ssr: false,
  loading: () => (
    <div className="flex h-[480px] lg:h-[540px] w-full items-center justify-center rounded-2xl border border-slate-200 bg-slate-100 text-sm text-slate-500">
      Loading interactive Greater Sydney map…
    </div>
  ),
});

interface RecommenderTabProps {
  workplaces: Workplace[];
}

export function RecommenderTab({ workplaces }: RecommenderTabProps) {
  const [inputMode, setInputMode] = useState<"budget" | "salary">("budget");
  const [weeklyBudget, setWeeklyBudget] = useState<number>(800);
  const [annualSalary, setAnnualSalary] = useState<number>(135000);
  const [workplaceId, setWorkplaceId] = useState<string>("barangaroo");
  const [bedrooms, setBedrooms] = useState<number>(2);
  const [departureHour, setDepartureHour] = useState<number>(8);
  const [weatherScenario, setWeatherScenario] = useState<"clear" | "rain" | "heavy_rain" | "storm">("clear");
  const [wBudget, setWBudget] = useState<number>(25);
  const [wCommute, setWCommute] = useState<number>(25);
  const [wReliability, setWReliability] = useState<number>(25);
  const [wLiveability, setWLiveability] = useState<number>(25);
  const [showCustomWeights, setShowCustomWeights] = useState<boolean>(false);

  const [data, setData] = useState<RecommendResponse | null>(null);
  const [selectedSlug, setSelectedSlug] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  const effectiveWeeklyBudget = useMemo(() => {
    if (inputMode === "salary") {
      // Standard Australian housing affordability benchmark: 30% of gross income
      return Math.round((annualSalary * 0.3) / 52 / 10) * 10;
    }
    return weeklyBudget;
  }, [inputMode, annualSalary, weeklyBudget]);

  const loadRecommendations = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchRecommendations({
        weekly_budget_aud: effectiveWeeklyBudget,
        annual_salary_aud: inputMode === "salary" ? annualSalary : null,
        workplace_id: workplaceId,
        bedrooms,
        departure_hour: departureHour,
        weather_scenario: weatherScenario,
        weight_budget: wBudget,
        weight_commute: wCommute,
        weight_reliability: wReliability,
        weight_liveability: wLiveability,
      });
      setData(res);
      setSelectedSlug((prev) => {
        if (prev && res.all_suburbs.some((s) => s.suburb_slug === prev)) return prev;
        return res.top_5[0]?.suburb_slug ?? null;
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load suburb recommendations");
    } finally {
      setLoading(false);
    }
  }, [
    effectiveWeeklyBudget,
    inputMode,
    annualSalary,
    workplaceId,
    bedrooms,
    departureHour,
    weatherScenario,
    wBudget,
    wCommute,
    wReliability,
    wLiveability,
  ]);

  useEffect(() => {
    const t = setTimeout(() => {
      void loadRecommendations();
    }, 180);
    return () => clearTimeout(t);
  }, [loadRecommendations]);

  const top5Slugs = useMemo(
    () => new Set((data?.top_5 ?? []).map((s) => s.suburb_slug)),
    [data]
  );

  const selectedSuburb: ScoredSuburb | null = useMemo(() => {
    if (!data) return null;
    return (
      data.all_suburbs.find((s) => s.suburb_slug === selectedSlug) ??
      data.top_5[0] ??
      null
    );
  }, [data, selectedSlug]);

  return (
    <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
      {/* Left Control Panel */}
      <aside className="xl:col-span-4 space-y-4">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-5">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-bold text-slate-900">Your Commute Profile</h2>
              <p className="text-xs text-slate-500">
                Scores 56 Sydney suburbs using real delay-adjusted travel times
              </p>
            </div>
            <SlidersHorizontal className="h-4 w-4 text-teal-600" />
          </div>

          {/* Budget vs Salary Toggle */}
          <div className="space-y-2.5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold text-slate-700">Budget Input Mode</span>
              <div className="inline-flex rounded-lg bg-slate-100 p-0.5 text-xs">
                <button
                  type="button"
                  onClick={() => setInputMode("budget")}
                  className={`rounded-md px-2.5 py-1 font-medium transition ${
                    inputMode === "budget"
                      ? "bg-white text-slate-900 shadow-xs"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  Weekly Rent
                </button>
                <button
                  type="button"
                  onClick={() => setInputMode("salary")}
                  className={`rounded-md px-2.5 py-1 font-medium transition ${
                    inputMode === "salary"
                      ? "bg-white text-slate-900 shadow-xs"
                      : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  Annual Salary
                </button>
              </div>
            </div>

            {inputMode === "budget" ? (
              <div>
                <div className="flex items-baseline justify-between mb-1">
                  <label className="text-xs text-slate-500">Target Weekly Rent</label>
                  <span className="font-mono text-lg font-bold text-teal-700 tabular-nums">
                    ${weeklyBudget}
                    <span className="text-xs font-normal text-slate-500">/wk</span>
                  </span>
                </div>
                <input
                  type="range"
                  min={450}
                  max={1600}
                  step={10}
                  value={weeklyBudget}
                  onChange={(e) => setWeeklyBudget(Number(e.target.value))}
                  className="sydney-slider w-full cursor-pointer"
                />
                <div className="flex justify-between text-[10px] font-mono text-slate-400">
                  <span>$450</span>
                  <span>$900</span>
                  <span>$1,600</span>
                </div>
              </div>
            ) : (
              <div>
                <div className="flex items-baseline justify-between mb-1">
                  <label className="text-xs text-slate-500">Gross Annual Salary (AUD)</label>
                  <span className="font-mono text-lg font-bold text-teal-700 tabular-nums">
                    ${(annualSalary / 1000).toFixed(0)}k
                  </span>
                </div>
                <input
                  type="range"
                  min={70000}
                  max={280000}
                  step={5000}
                  value={annualSalary}
                  onChange={(e) => setAnnualSalary(Number(e.target.value))}
                  className="sydney-slider w-full cursor-pointer"
                />
                <div className="mt-1 flex items-center justify-between text-[11px] text-slate-500">
                  <span>30% housing-stress budget cap:</span>
                  <span className="font-mono font-semibold text-slate-800">
                    ${effectiveWeeklyBudget}/wk
                  </span>
                </div>
              </div>
            )}
          </div>

          {/* Searchable All-Sydney Workplace Hub */}
          <WorkplaceSearchCombobox
            workplaces={
              workplaces.length > 0
                ? workplaces
                : [
                    { workplace_id: "barangaroo", workplace_name: "Barangaroo", hub_station: "Barangaroo Metro / Wynyard", postcode: "2000", region: "Inner City", lat: -33.8617, lng: 151.2017, sector_focus: "", lines: ["M1", "T1", "T2", "T4", "T8", "T9"] },
                    { workplace_id: "sydney-cbd", workplace_name: "Sydney CBD (Wynyard / Town Hall)", hub_station: "Town Hall / Martin Place", postcode: "2000", region: "Inner City", lat: -33.8688, lng: 151.2093, sector_focus: "", lines: ["M1", "T1", "T2", "T4", "T8", "T9"] },
                    { workplace_id: "parramatta", workplace_name: "Parramatta CBD", hub_station: "Parramatta Station", postcode: "2150", region: "Western Sydney", lat: -33.815, lng: 151.0011, sector_focus: "", lines: ["T1", "T5"] },
                    { workplace_id: "liverpool", workplace_name: "Liverpool", hub_station: "Liverpool Interchange", postcode: "2170", region: "South West", lat: -33.9249, lng: 150.9255, sector_focus: "", lines: ["T2", "T3", "T5"] },
                    { workplace_id: "cabramatta", workplace_name: "Cabramatta", hub_station: "Cabramatta Station", postcode: "2166", region: "South West", lat: -33.8944, lng: 150.9372, sector_focus: "", lines: ["T2", "T3", "T5"] },
                  ]
            }
            value={workplaceId}
            onChange={setWorkplaceId}
          />

          {/* Dwelling & Weather */}
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-700">Property Type</label>
              <div className="grid grid-cols-3 gap-1 rounded-xl bg-slate-100 p-1">
                {[
                  { beds: 1, label: "1BR" },
                  { beds: 2, label: "2BR" },
                  { beds: 3, label: "3BR+" },
                ].map((opt) => (
                  <button
                    key={opt.beds}
                    type="button"
                    onClick={() => setBedrooms(opt.beds)}
                    className={`rounded-lg py-1.5 text-xs font-semibold transition ${
                      bedrooms === opt.beds
                        ? "bg-white text-slate-900 shadow-xs"
                        : "text-slate-600 hover:text-slate-900"
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>
            </div>

            <div className="space-y-1.5">
              <label className="flex items-center gap-1 text-xs font-semibold text-slate-700">
                <Clock className="h-3.5 w-3.5 text-slate-500" />
                Departure Hour
              </label>
              <select
                value={departureHour}
                onChange={(e) => setDepartureHour(Number(e.target.value))}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-2 text-xs font-semibold text-slate-900 focus:border-teal-500 focus:bg-white focus:outline-hidden"
              >
                {Array.from({ length: 16 }, (_, i) => i + 6).map((h) => (
                  <option key={h} value={h}>
                    {String(h).padStart(2, "0")}:00 {h >= 7 && h <= 9 ? "(AM Peak)" : h >= 16 && h <= 18 ? "(PM Peak)" : ""}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Weather Scenario (triggers real ML GBDT re-scoring!) */}
          <div className="space-y-1.5">
            <label className="flex items-center gap-1.5 text-xs font-semibold text-slate-700">
              <CloudRain className="h-3.5 w-3.5 text-slate-500" />
              Weather Stress-Test (Re-runs GBDT Delay Model)
            </label>
            <div className="grid grid-cols-4 gap-1.5">
              {[
                { id: "clear", label: "Clear" },
                { id: "rain", label: "Rain" },
                { id: "heavy_rain", label: "Heavy" },
                { id: "storm", label: "Storm" },
              ].map((w) => (
                <button
                  key={w.id}
                  type="button"
                  onClick={() => setWeatherScenario(w.id as "clear" | "rain" | "heavy_rain" | "storm")}
                  className={`rounded-lg border px-2 py-1.5 text-xs font-semibold transition ${
                    weatherScenario === w.id
                      ? "border-teal-600 bg-teal-50 text-teal-800"
                      : "border-slate-200 bg-white text-slate-600 hover:border-slate-300"
                  }`}
                >
                  {w.label}
                </button>
              ))}
            </div>
          </div>

          {/* Priority Weights — Balanced (All) by default with 1-click presets */}
          {(() => {
            const activePreset = PRIORITY_PRESETS.find(
              (p) =>
                p.w[0] === wBudget &&
                p.w[1] === wCommute &&
                p.w[2] === wReliability &&
                p.w[3] === wLiveability
            );
            const totalW = wBudget + wCommute + wReliability + wLiveability || 1;
            const norm = (v: number) => Math.round((v / totalW) * 100);
            return (
              <div className="space-y-3 border-t border-slate-100 pt-4">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-slate-700">Priorities</span>
                  <span className="rounded-full border border-teal-200 bg-teal-50 px-2 py-0.5 text-[10px] font-semibold text-teal-800">
                    {activePreset ? `${activePreset.label} · ${activePreset.short}` : "Custom weights"}
                  </span>
                </div>

                {/* 1-click Lifestyle Presets */}
                <div className="flex flex-wrap gap-1.5">
                  {PRIORITY_PRESETS.map((preset) => {
                    const isActive = activePreset?.id === preset.id;
                    return (
                      <button
                        key={preset.id}
                        type="button"
                        onClick={() => {
                          setWBudget(preset.w[0]);
                          setWCommute(preset.w[1]);
                          setWReliability(preset.w[2]);
                          setWLiveability(preset.w[3]);
                        }}
                        className={`rounded-full border px-2.5 py-1 text-[11px] font-semibold transition ${
                          isActive
                            ? "border-teal-600 bg-teal-600 text-white shadow-xs"
                            : "border-slate-200 bg-white text-slate-600 hover:border-teal-300 hover:text-teal-700"
                        }`}
                      >
                        {preset.label}
                      </button>
                    );
                  })}
                </div>

                {/* Collapsible Custom Sliders */}
                <div className="pt-0.5">
                  <button
                    type="button"
                    onClick={() => setShowCustomWeights((prev) => !prev)}
                    className="flex w-full items-center justify-between rounded-lg border border-slate-200/80 bg-slate-50 px-2.5 py-1.5 text-[11px] font-medium text-slate-600 transition hover:bg-slate-100 hover:text-slate-800"
                    aria-expanded={showCustomWeights}
                  >
                    <span className="inline-flex items-center gap-1.5">
                      <SlidersHorizontal className="h-3 w-3 text-slate-400" />
                      Customize weights (optional)
                    </span>
                    <ChevronDown
                      className={`h-3.5 w-3.5 text-slate-400 transition-transform ${
                        showCustomWeights ? "rotate-180" : ""
                      }`}
                    />
                  </button>

                  {showCustomWeights && (
                    <div className="mt-2.5 space-y-2.5 rounded-xl border border-slate-200/80 bg-slate-50/60 p-3">
                      {[
                        { label: "Budget Fit", val: wBudget, set: setWBudget },
                        { label: "Commute Speed", val: wCommute, set: setWCommute },
                        { label: "Rail Reliability", val: wReliability, set: setWReliability },
                        { label: "Liveability & Safety", val: wLiveability, set: setWLiveability },
                      ].map((item) => (
                        <div key={item.label} className="space-y-1">
                          <div className="flex justify-between text-xs">
                            <span className="text-slate-600">{item.label}</span>
                            <span className="font-mono font-semibold text-slate-800 tabular-nums">
                              {norm(item.val)}%
                            </span>
                          </div>
                          <input
                            type="range"
                            min={0}
                            max={100}
                            step={5}
                            value={item.val}
                            onChange={(e) => item.set(Number(e.target.value))}
                            className="sydney-slider h-1.5 w-full cursor-pointer"
                          />
                        </div>
                      ))}

                      {activePreset?.id !== "balanced" && (
                        <button
                          type="button"
                          onClick={() => {
                            setWBudget(25);
                            setWCommute(25);
                            setWReliability(25);
                            setWLiveability(25);
                          }}
                          className="mt-1 inline-flex items-center gap-1 text-[11px] font-semibold text-teal-700 hover:text-teal-900"
                        >
                          <RotateCcw className="h-3 w-3" />
                          Reset to Balanced (25% each)
                        </button>
                      )}
                    </div>
                  )}
                </div>
              </div>
            );
          })()}
        </div>

        {/* Summary KPI Strip */}
        {data && (
          <div className="grid grid-cols-2 gap-3">
            <div className="rounded-2xl border border-slate-200 bg-white p-3.5 shadow-xs">
              <div className="text-[11px] font-medium text-slate-500">Within Budget</div>
              <div className="mt-1 font-mono text-xl font-bold text-slate-900 tabular-nums">
                {data.query_summary.suburbs_within_budget}
                <span className="text-xs font-normal text-slate-400">
                  /{data.query_summary.total_suburbs_evaluated}
                </span>
              </div>
              <div className="text-[11px] text-teal-700">suburbs ≤ ${effectiveWeeklyBudget}/wk</div>
            </div>
            <div className="rounded-2xl border border-slate-200 bg-white p-3.5 shadow-xs">
              <div className="text-[11px] font-medium text-slate-500">Weather Impact</div>
              <div className="mt-1 text-sm font-bold leading-snug text-slate-900">
                {data.query_summary.weather_label}
              </div>
              <div className="text-[11px] text-slate-500">
                Sydney baseline: {data.query_summary.sydney_baseline_score}/100
              </div>
            </div>
          </div>
        )}
      </aside>

      {/* Main Map + Top 5 + SHAP Breakdown */}
      <section className="xl:col-span-8 space-y-5">
        {error && (
          <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
            {error}
          </div>
        )}

        {/* Interactive Greater Sydney Map */}
        <div className="relative">
          <SydneyMap
            suburbs={data?.all_suburbs ?? []}
            top5Slugs={top5Slugs}
            selectedSlug={selectedSlug}
            workplace={data?.workplace ?? null}
            onSelectSuburb={(slug) => setSelectedSlug(slug)}
          />
          {loading && (
            <div className="absolute right-3 top-3 z-[500] rounded-full bg-slate-900/85 px-3 py-1 text-xs font-medium text-white shadow-sm backdrop-blur">
              Re-scoring 56 suburbs…
            </div>
          )}
        </div>

        {/* Selected Suburb Explainable AI (SHAP) Panel */}
        {selectedSuburb && (
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
            <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-100 pb-4">
              <div>
                <div className="flex items-center gap-2.5">
                  <span className="inline-flex h-6 items-center rounded-full bg-teal-50 px-2.5 text-xs font-bold text-teal-800 border border-teal-200">
                    Rank #{selectedSuburb.rank}
                  </span>
                  <h3 className="text-lg font-extrabold text-slate-900">
                    {selectedSuburb.suburb_name}{" "}
                    <span className="font-mono text-sm font-medium text-slate-400">
                      NSW {selectedSuburb.postcode}
                    </span>
                  </h3>
                  <LineBadge code={selectedSuburb.primary_line} colorHex={selectedSuburb.line_color} size="md" />
                </div>
                <p className="mt-1 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-slate-500">
                  <span className="inline-flex items-center gap-1">
                    <MapPin className="h-3.5 w-3.5" />
                    {selectedSuburb.region} · {selectedSuburb.nearest_station} ({selectedSuburb.walk_to_station_mins}m walk)
                  </span>
                  <span className="inline-flex items-center gap-1 font-medium text-teal-700">
                    <Sparkles className="h-3.5 w-3.5" />
                    {selectedSuburb.highlight_tag}
                  </span>
                </p>
              </div>

              <div className="flex items-center gap-4">
                <div className="text-right">
                  <div className="text-[11px] uppercase tracking-wider text-slate-400 font-semibold">
                    Match Score
                  </div>
                  <div className="font-mono text-2xl font-extrabold text-slate-900 tabular-nums">
                    {selectedSuburb.match_score}
                    <span className="text-sm font-normal text-slate-400">/100</span>
                  </div>
                </div>
              </div>
            </div>

            <div className="mt-4 grid grid-cols-1 gap-6 lg:grid-cols-12">
              {/* SHAP Waterfall Explanation */}
              <div className="lg:col-span-7">
                <ShapWaterfall
                  title="Why this suburb scored here (SHAP vs. Sydney Median)"
                  items={selectedSuburb.shap_breakdown}
                  baseValue={selectedSuburb.baseline_score}
                  finalValue={selectedSuburb.match_score}
                  unit=" pts"
                  mode="score"
                />
              </div>

              {/* Key Ground-Truth Metrics */}
              <div className="lg:col-span-5 grid grid-cols-2 gap-2.5 text-xs">
                <div className="rounded-xl bg-slate-50 p-3 border border-slate-100">
                  <div className="flex items-center gap-1 text-slate-500">
                    <DollarSign className="h-3.5 w-3.5 text-teal-600" />
                    Weekly Rent ({bedrooms}BR)
                  </div>
                  <div className="mt-1 font-mono text-base font-bold text-slate-900 tabular-nums">
                    ${selectedSuburb.weekly_rent_aud}/wk
                  </div>
                  <div
                    className={`text-[11px] font-medium ${
                      selectedSuburb.within_budget ? "text-teal-700" : "text-rose-600"
                    }`}
                  >
                    {selectedSuburb.within_budget
                      ? `$${Math.abs(selectedSuburb.budget_delta_aud)}/wk under budget`
                      : `$${Math.abs(selectedSuburb.budget_delta_aud)}/wk over budget`}
                  </div>
                </div>

                <div className="rounded-xl bg-slate-50 p-3 border border-slate-100">
                  <div className="flex items-center gap-1 text-slate-500">
                    <TrainFront className="h-3.5 w-3.5 text-teal-600" />
                    Real Commute
                  </div>
                  <div className="mt-1 font-mono text-base font-bold text-slate-900 tabular-nums">
                    {selectedSuburb.effective_commute_mins} min
                  </div>
                  <div className="text-[11px] text-slate-500">
                    Sched {selectedSuburb.scheduled_commute_mins}m{" "}
                    <span className="font-semibold text-rose-600">
                      +{selectedSuburb.predicted_delay_mins}m delay
                    </span>
                  </div>
                </div>

                <div className="rounded-xl bg-slate-50 p-3 border border-slate-100">
                  <div className="flex items-center gap-1 text-slate-500">
                    <ShieldCheck className="h-3.5 w-3.5 text-teal-600" />
                    On-Time & P90
                  </div>
                  <div className="mt-1 font-mono text-base font-bold text-teal-700 tabular-nums">
                    {selectedSuburb.on_time_rate_pct}%
                  </div>
                  <div className="text-[11px] text-slate-500">
                    P90 worst-case +{selectedSuburb.p90_delay_mins}m
                  </div>
                </div>

                <div className="rounded-xl bg-slate-50 p-3 border border-slate-100">
                  <div className="flex items-center gap-1 text-slate-500">
                    <TrendingUp className="h-3.5 w-3.5 text-teal-600" />
                    ABS & Liveability
                  </div>
                  <div className="mt-1 font-mono text-base font-bold text-slate-900 tabular-nums">
                    {selectedSuburb.liveability_index}/100
                  </div>
                  <div className="text-[11px] text-slate-500">
                    SEIFA {selectedSuburb.seifa_irsad} · YoY +{selectedSuburb.rent_yoy_pct}%
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Top 5 Optimal Suburbs Cards */}
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold uppercase tracking-wider text-slate-600">
              Top 5 Recommended Suburbs for {data?.workplace.workplace_name ?? "Your Hub"}
            </h3>
            <span className="text-xs text-slate-500">Click any card to inspect SHAP & center map</span>
          </div>

          <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-5">
            {(data?.top_5 ?? []).map((s, idx) => {
              const active = s.suburb_slug === selectedSuburb?.suburb_slug;
              return (
                <button
                  key={s.suburb_slug}
                  type="button"
                  onClick={() => setSelectedSlug(s.suburb_slug)}
                  className={`group text-left rounded-2xl border p-3.5 transition ${
                    active
                      ? "border-teal-600 bg-teal-50/40 ring-2 ring-teal-500/20 shadow-sm"
                      : "border-slate-200 bg-white hover:border-slate-300 hover:shadow-xs"
                  }`}
                >
                  <div className="flex items-center justify-between gap-1">
                    <span
                      className={`inline-flex h-5 w-5 items-center justify-center rounded-full text-[11px] font-bold ${
                        active ? "bg-teal-600 text-white" : "bg-slate-900 text-white"
                      }`}
                    >
                      {idx + 1}
                    </span>
                    <LineBadge code={s.primary_line} colorHex={s.line_color} size="xs" />
                  </div>

                  <div className="mt-2 font-bold text-slate-900 text-sm truncate">
                    {s.suburb_name}
                  </div>
                  <div className="text-[11px] text-slate-500 truncate">{s.region}</div>

                  <div className="mt-3 space-y-1 border-t border-slate-100 pt-2.5 text-xs tabular-nums">
                    <div className="flex justify-between">
                      <span className="text-slate-500">Rent</span>
                      <span className="font-mono font-bold text-slate-900">${s.weekly_rent_aud}/wk</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-500">Real Time</span>
                      <span className="font-mono font-semibold text-slate-800">
                        {s.effective_commute_mins}m
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-slate-500">On-Time</span>
                      <span className="font-mono font-semibold text-teal-700">{s.on_time_rate_pct}%</span>
                    </div>
                  </div>

                  <div className="mt-2.5 flex items-center justify-between rounded-lg bg-slate-100/80 px-2 py-1 text-[11px]">
                    <span className="text-slate-500">Score</span>
                    <span className="font-mono font-extrabold text-slate-900">{s.match_score}</span>
                  </div>
                </button>
              );
            })}
          </div>
        </div>
      </section>
    </div>
  );
}
