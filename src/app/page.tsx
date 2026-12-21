"use client";

import React, { useEffect, useState } from "react";
import {
  BrainCircuit,
  CloudSun,
  Compass,
  Database,
  Flame,
  Layers,
  Map as MapIcon,
} from "lucide-react";
import { fetchBootstrap } from "@/lib/api";
import type { BootstrapResponse } from "@/lib/types";
import { DelayPredictorTab } from "@/components/DelayPredictorTab";
import { HeatmapTab } from "@/components/HeatmapTab";
import { PipelineTab } from "@/components/PipelineTab";
import { RecommenderTab } from "@/components/RecommenderTab";

type TabKey = "recommender" | "heatmap" | "predictor" | "pipeline";

export default function HomePage() {
  const [activeTab, setActiveTab] = useState<TabKey>("recommender");
  const [boot, setBoot] = useState<BootstrapResponse | null>(null);

  useEffect(() => {
    fetchBootstrap()
      .then((res) => setBoot(res))
      .catch(() => {
        // Tabs also handle individual loading cleanly
      });
  }, []);

  const tabs: { id: TabKey; label: string; badge: string; icon: React.ReactNode }[] = [
    {
      id: "recommender",
      label: "Suburb Finder & Map",
      badge: "SWE + DS",
      icon: <MapIcon className="h-4 w-4" />,
    },
    {
      id: "heatmap",
      label: "Delay & Rent Heatmaps",
      badge: "DA",
      icon: <Flame className="h-4 w-4" />,
    },
    {
      id: "predictor",
      label: "ML Delay & TreeSHAP",
      badge: "DS",
      icon: <BrainCircuit className="h-4 w-4" />,
    },
    {
      id: "pipeline",
      label: "Medallion Pipeline",
      badge: "DE",
      icon: <Layers className="h-4 w-4" />,
    },
  ];

  return (
    <div className="min-h-screen flex flex-col">
      {/* Top Navigation & Telemetry Header */}
      <header className="sticky top-0 z-30 border-b border-slate-200/90 bg-white/90 backdrop-blur-md">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="flex flex-wrap items-center justify-between gap-3 py-3.5">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-slate-900 text-teal-400 shadow-xs">
                <Compass className="h-5 w-5" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <h1 className="text-base sm:text-lg font-extrabold tracking-tight text-slate-900">
                    Sydney Commute &amp; Liveability Intelligence
                  </h1>
                  <span className="hidden md:inline-flex items-center rounded-full bg-teal-50 border border-teal-200 px-2 py-0.5 text-[10px] font-bold uppercase tracking-wider text-teal-800">
                    NSW PostGIS + GBDT
                  </span>
                </div>
                <p className="text-xs text-slate-500">
                  Real delay-adjusted Sydney Trains &amp; Metro commutes × NSW Fair Trading rents × Explainable AI
                </p>
              </div>
            </div>

            {/* Live Sydney Telemetry Pills */}
            <div className="flex flex-wrap items-center gap-2 text-xs">
              {boot?.live_weather && (
                <div className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 font-medium text-slate-700">
                  <CloudSun className="h-3.5 w-3.5 text-amber-500" />
                  <span>Sydney</span>
                  <span className="font-mono font-bold text-slate-900 tabular-nums">
                    {boot.live_weather.temp_c}°C
                  </span>
                  <span className="text-slate-400">·</span>
                  <span className="font-mono text-slate-600 tabular-nums">
                    {boot.live_weather.rainfall_mm}mm
                  </span>
                </div>
              )}

              <div className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 font-medium text-emerald-800">
                <Database className="h-3.5 w-3.5" />
                <span className="font-mono text-[11px] font-semibold">
                  {boot?.data_source === "supabase_live" || boot?.data_source === "supabase_live_cached"
                    ? "Supabase Sydney Live"
                    : "Supabase Connected"}
                </span>
              </div>
            </div>
          </div>

          {/* 4-Pillar Role Navigation Tabs */}
          <nav className="-mb-px flex items-center gap-1 overflow-x-auto pb-0.5" aria-label="Primary Tabs">
            {tabs.map((tab) => {
              const active = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setActiveTab(tab.id)}
                  className={`inline-flex shrink-0 items-center gap-2 border-b-2 px-3.5 py-2.5 text-xs sm:text-sm font-semibold transition ${
                    active
                      ? "border-teal-600 text-teal-700"
                      : "border-transparent text-slate-600 hover:border-slate-300 hover:text-slate-900"
                  }`}
                >
                  {tab.icon}
                  <span>{tab.label}</span>
                  <span
                    className={`rounded-md px-1.5 py-0.5 font-mono text-[10px] font-bold ${
                      active
                        ? "bg-teal-100 text-teal-800"
                        : "bg-slate-100 text-slate-500"
                    }`}
                  >
                    {tab.badge}
                  </span>
                </button>
              );
            })}
          </nav>
        </div>
      </header>

      {/* Active Workspace */}
      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
        {activeTab === "recommender" && (
          <RecommenderTab workplaces={boot?.workplaces ?? []} />
        )}
        {activeTab === "heatmap" && <HeatmapTab />}
        {activeTab === "predictor" && (
          <DelayPredictorTab lines={boot?.transit_lines ?? []} />
        )}
        {activeTab === "pipeline" && <PipelineTab />}
      </main>

      {/* Clean Portfolio Footer */}
      <footer className="border-t border-slate-200 bg-white py-4 text-xs text-slate-500">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2 px-4 sm:px-6 lg:px-8">
          <div>
            <strong>Sydney Commute &amp; Liveability Intelligence</strong> · Data Sources: TfNSW Open Data GTFS-RT, NSW Fair Trading Bonds, ABS 2021 Census, BOM Weather
          </div>
          <div className="font-mono text-[11px] text-slate-400">
            Next.js 15 · FastAPI · scikit-learn GBDT + Exact TreeSHAP · Supabase PostGIS · Vercel
          </div>
        </div>
      </footer>
    </div>
  );
}
