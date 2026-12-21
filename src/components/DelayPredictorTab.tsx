"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle, BrainCircuit, CloudRain, Cpu, Gauge, Thermometer, Wind } from "lucide-react";
import { fetchDelayPrediction } from "@/lib/api";
import type { DelayPredictionResponse, TransitLine } from "@/lib/types";
import { LineBadge } from "./LineBadge";
import { ShapWaterfall } from "./ShapWaterfall";

interface DelayPredictorTabProps {
  lines: TransitLine[];
}

const PRESETS = [
  {
    name: "T1 8AM Heavy Rain + Signal Fault",
    line_code: "T1",
    hour_of_day: 8,
    day_of_week: 1,
    is_public_holiday: false,
    rainfall_mm: 16.0,
    wind_kmh: 34.0,
    temp_c: 18.0,
    recent_incidents: 1,
  },
  {
    name: "M1 Metro 8AM Storm Resilience",
    line_code: "M1",
    hour_of_day: 8,
    day_of_week: 2,
    is_public_holiday: false,
    rainfall_mm: 22.0,
    wind_kmh: 44.0,
    temp_c: 17.0,
    recent_incidents: 1,
  },
  {
    name: "T8 Airport 5PM Friday Peak",
    line_code: "T8",
    hour_of_day: 17,
    day_of_week: 4,
    is_public_holiday: false,
    rainfall_mm: 4.5,
    wind_kmh: 22.0,
    temp_c: 24.0,
    recent_incidents: 0,
  },
  {
    name: "T4 Sunday Midday Clear",
    line_code: "T4",
    hour_of_day: 12,
    day_of_week: 6,
    is_public_holiday: false,
    rainfall_mm: 0.0,
    wind_kmh: 12.0,
    temp_c: 23.0,
    recent_incidents: 0,
  },
];

const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

export function DelayPredictorTab({ lines }: DelayPredictorTabProps) {
  const [lineCode, setLineCode] = useState("T1");
  const [hour, setHour] = useState(8);
  const [dow, setDow] = useState(1);
  const [isHoliday, setIsHoliday] = useState(false);
  const [rainfall, setRainfall] = useState(12.0);
  const [wind, setWind] = useState(28.0);
  const [temp, setTemp] = useState(19.0);
  const [incidents, setIncidents] = useState(1);

  const [result, setResult] = useState<DelayPredictionResponse | null>(null);
  const [loading, setLoading] = useState(true);

  const runPrediction = useCallback(async () => {
    setLoading(true);
    try {
      const res = await fetchDelayPrediction({
        line_code: lineCode,
        hour_of_day: hour,
        day_of_week: dow,
        is_public_holiday: isHoliday,
        rainfall_mm: rainfall,
        wind_kmh: wind,
        temp_c: temp,
        recent_incidents: incidents,
      });
      setResult(res);
    } finally {
      setLoading(false);
    }
  }, [lineCode, hour, dow, isHoliday, rainfall, wind, temp, incidents]);

  useEffect(() => {
    const t = setTimeout(() => {
      void runPrediction();
    }, 150);
    return () => clearTimeout(t);
  }, [runPrediction]);

  const applyPreset = (p: (typeof PRESETS)[number]) => {
    setLineCode(p.line_code);
    setHour(p.hour_of_day);
    setDow(p.day_of_week);
    setIsHoliday(p.is_public_holiday);
    setRainfall(p.rainfall_mm);
    setWind(p.wind_kmh);
    setTemp(p.temp_c);
    setIncidents(p.recent_incidents);
  };

  const pred = result?.prediction;
  const card = result?.model_card;

  const riskBadgeClass =
    pred?.risk_tier === "Severe"
      ? "bg-rose-100 text-rose-800 border-rose-200"
      : pred?.risk_tier === "High"
        ? "bg-amber-100 text-amber-800 border-amber-200"
        : pred?.risk_tier === "Moderate"
          ? "bg-sky-100 text-sky-800 border-sky-200"
          : "bg-teal-100 text-teal-800 border-teal-200";

  return (
    <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
      {/* Left Scenario Inputs */}
      <div className="xl:col-span-5 space-y-4">
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-5">
          <div>
            <div className="flex items-center gap-2">
              <BrainCircuit className="h-4 w-4 text-teal-600" />
              <h2 className="text-base font-bold text-slate-900">
                Live Transit Delay Simulator (GBDT + TreeSHAP)
              </h2>
            </div>
            <p className="mt-1 text-xs text-slate-500">
              Adjust Sydney line, peak hour, BOM weather, and active incidents to inspect exact Lundberg-Lee TreeSHAP explanations.
            </p>
          </div>

          {/* 1-Click Presets */}
          <div className="space-y-1.5">
            <span className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              Quick Sydney Scenarios
            </span>
            <div className="grid grid-cols-2 gap-1.5">
              {PRESETS.map((p) => (
                <button
                  key={p.name}
                  type="button"
                  onClick={() => applyPreset(p)}
                  className="rounded-xl border border-slate-200 bg-slate-50 px-2.5 py-2 text-left text-[11px] font-semibold text-slate-700 transition hover:border-teal-500 hover:bg-teal-50/50 hover:text-teal-900"
                >
                  {p.name}
                </button>
              ))}
            </div>
          </div>

          {/* Transit Line & Day */}
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-700">TfNSW Line</label>
              <select
                value={lineCode}
                onChange={(e) => setLineCode(e.target.value)}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-semibold text-slate-900"
              >
                {(lines.length > 0
                  ? lines
                  : [
                      { line_code: "T1", line_name: "North Shore & Western Line" },
                      { line_code: "T4", line_name: "Eastern Suburbs & Illawarra" },
                      { line_code: "T8", line_name: "Airport & South Line" },
                      { line_code: "M1", line_name: "Sydney Metro M1" },
                    ]
                ).map((l) => (
                  <option key={l.line_code} value={l.line_code}>
                    {l.line_code} — {l.line_name}
                  </option>
                ))}
              </select>
            </div>

            <div className="space-y-1.5">
              <label className="text-xs font-semibold text-slate-700">Day of Week</label>
              <select
                value={dow}
                onChange={(e) => setDow(Number(e.target.value))}
                className="w-full rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-semibold text-slate-900"
              >
                {DAYS.map((d, idx) => (
                  <option key={d} value={idx}>
                    {d}
                  </option>
                ))}
              </select>
            </div>
          </div>

          {/* Sliders */}
          <div className="space-y-3.5">
            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="font-medium text-slate-700">Departure Hour</span>
                <span className="font-mono font-bold text-slate-900">
                  {String(hour).padStart(2, "0")}:00
                </span>
              </div>
              <input
                type="range"
                min={5}
                max={22}
                value={hour}
                onChange={(e) => setHour(Number(e.target.value))}
                className="sydney-slider w-full"
              />
            </div>

            <div>
              <div className="flex justify-between text-xs mb-1">
                <span className="inline-flex items-center gap-1 font-medium text-slate-700">
                  <CloudRain className="h-3.5 w-3.5 text-sky-600" />
                  BOM Rainfall Intensity
                </span>
                <span className="font-mono font-bold text-slate-900">{rainfall.toFixed(1)} mm/hr</span>
              </div>
              <input
                type="range"
                min={0}
                max={35}
                step={0.5}
                value={rainfall}
                onChange={(e) => setRainfall(Number(e.target.value))}
                className="sydney-slider w-full"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <div className="flex justify-between text-xs mb-1">
                  <span className="inline-flex items-center gap-1 text-slate-600">
                    <Wind className="h-3.5 w-3.5" />
                    Wind
                  </span>
                  <span className="font-mono font-semibold">{wind} km/h</span>
                </div>
                <input
                  type="range"
                  min={5}
                  max={65}
                  value={wind}
                  onChange={(e) => setWind(Number(e.target.value))}
                  className="sydney-slider w-full"
                />
              </div>

              <div>
                <div className="flex justify-between text-xs mb-1">
                  <span className="inline-flex items-center gap-1 text-slate-600">
                    <Thermometer className="h-3.5 w-3.5" />
                    Temp
                  </span>
                  <span className="font-mono font-semibold">{temp} °C</span>
                </div>
                <input
                  type="range"
                  min={8}
                  max={42}
                  value={temp}
                  onChange={(e) => setTemp(Number(e.target.value))}
                  className="sydney-slider w-full"
                />
              </div>
            </div>

            <div className="flex items-center justify-between gap-3 pt-1">
              <div className="space-y-1 flex-1">
                <label className="flex items-center gap-1 text-xs font-semibold text-slate-700">
                  <AlertTriangle className="h-3.5 w-3.5 text-amber-500" />
                  Active Corridor Incidents
                </label>
                <div className="grid grid-cols-4 gap-1 rounded-xl bg-slate-100 p-1">
                  {[0, 1, 2, 3].map((cnt) => (
                    <button
                      key={cnt}
                      type="button"
                      onClick={() => setIncidents(cnt)}
                      className={`rounded-lg py-1 text-xs font-bold transition ${
                        incidents === cnt
                          ? "bg-slate-900 text-white"
                          : "text-slate-600 hover:text-slate-900"
                      }`}
                    >
                      {cnt}
                    </button>
                  ))}
                </div>
              </div>

              <label className="mt-5 inline-flex items-center gap-2 rounded-xl border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-700 cursor-pointer hover:bg-slate-50">
                <input
                  type="checkbox"
                  checked={isHoliday}
                  onChange={(e) => setIsHoliday(e.target.checked)}
                  className="rounded accent-teal-600"
                />
                NSW Holiday
              </label>
            </div>
          </div>
        </div>
      </div>

      {/* Right Prediction + Exact TreeSHAP + Model Card */}
      <div className="xl:col-span-7 space-y-5">
        {pred && (
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
              <div className="flex items-center gap-2.5">
                <LineBadge code={pred.line_code} colorHex={pred.color_hex} size="md" />
                <div>
                  <h3 className="text-base font-bold text-slate-900">{pred.line_name}</h3>
                  <p className="text-xs text-slate-500">
                    {pred.mode} · Real-time GBDT Inference v{pred.model_version}
                  </p>
                </div>
              </div>
              <span className={`rounded-full border px-3 py-1 text-xs font-bold ${riskBadgeClass}`}>
                {pred.risk_tier} Delay Risk {loading ? "…" : ""}
              </span>
            </div>

            {/* 3 Hero ML KPIs */}
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <div className="rounded-2xl bg-slate-900 p-4 text-white">
                <div className="text-[11px] uppercase tracking-wider text-slate-400 font-semibold">
                  Expected Delay
                </div>
                <div className="mt-1 font-mono text-3xl font-extrabold tabular-nums">
                  +{pred.expected_delay_mins.toFixed(1)}
                  <span className="ml-1 text-sm font-normal text-slate-400">min</span>
                </div>
                <div className="mt-1 text-[11px] text-slate-300">
                  Network base: {pred.base_delay_mins.toFixed(2)} min
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
                <div className="flex items-center gap-1 text-[11px] uppercase tracking-wider text-slate-500 font-semibold">
                  <Gauge className="h-3.5 w-3.5 text-rose-500" />
                  Delay Prob (≥5m)
                </div>
                <div className="mt-1 font-mono text-3xl font-extrabold text-slate-900 tabular-nums">
                  {pred.delay_prob_pct.toFixed(1)}%
                </div>
                <div className="mt-1 text-[11px] text-teal-700 font-medium">
                  On-time likelihood: {pred.on_time_prob_pct.toFixed(1)}%
                </div>
              </div>

              <div className="rounded-2xl border border-slate-200 bg-slate-50 p-4">
                <div className="text-[11px] uppercase tracking-wider text-slate-500 font-semibold">
                  P90 Worst-Case
                </div>
                <div className="mt-1 font-mono text-3xl font-extrabold text-rose-600 tabular-nums">
                  +{pred.p90_delay_mins.toFixed(1)}
                  <span className="ml-1 text-sm font-normal text-slate-500">min</span>
                </div>
                <div className="mt-1 text-[11px] text-slate-500">
                  90th percentile buffer advice
                </div>
              </div>
            </div>

            {/* Exact TreeSHAP Waterfall */}
            <div className="rounded-2xl border border-slate-200/80 bg-slate-50/70 p-4">
              <ShapWaterfall
                title="Exact TreeSHAP Feature Attribution (Lundberg-Lee Algorithm)"
                items={pred.shap_breakdown}
                baseValue={pred.base_delay_mins}
                finalValue={pred.expected_delay_mins}
                unit="m"
                mode="delay"
              />
            </div>
          </div>
        )}

        {/* Model Card & Global Feature Importance */}
        {card && (
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Cpu className="h-4 w-4 text-teal-600" />
                <h3 className="text-sm font-bold text-slate-900">
                  ML Model Card &amp; Held-Out Test Metrics ({card.training_rows.toLocaleString()} rows)
                </h3>
              </div>
              <span className="font-mono text-[11px] text-slate-500">80/20 Stratified Split</span>
            </div>

            <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-4 text-center tabular-nums">
              <div className="rounded-xl border border-slate-100 bg-slate-50 p-3">
                <div className="text-[10px] font-semibold uppercase text-slate-400">Classifier ROC-AUC</div>
                <div className="mt-0.5 font-mono text-lg font-extrabold text-teal-700">
                  {card.classifier_metrics.roc_auc.toFixed(3)}
                </div>
              </div>
              <div className="rounded-xl border border-slate-100 bg-slate-50 p-3">
                <div className="text-[10px] font-semibold uppercase text-slate-400">Regressor MAE</div>
                <div className="mt-0.5 font-mono text-lg font-extrabold text-slate-900">
                  {card.regressor_metrics.mae_mins.toFixed(2)}m
                </div>
              </div>
              <div className="rounded-xl border border-slate-100 bg-slate-50 p-3">
                <div className="text-[10px] font-semibold uppercase text-slate-400">Regressor R²</div>
                <div className="mt-0.5 font-mono text-lg font-extrabold text-slate-900">
                  {card.regressor_metrics.r2_score.toFixed(3)}
                </div>
              </div>
              <div className="rounded-xl border border-slate-100 bg-slate-50 p-3">
                <div className="text-[10px] font-semibold uppercase text-slate-400">Accuracy / F1</div>
                <div className="mt-0.5 font-mono text-lg font-extrabold text-slate-900">
                  {(card.classifier_metrics.accuracy * 100).toFixed(1)}%
                </div>
              </div>
            </div>

            <div className="space-y-2 pt-1">
              <div className="text-xs font-semibold text-slate-600">
                Top Global Feature Importances (Delay Regressor)
              </div>
              {card.global_feature_importances.slice(0, 6).map((fi) => (
                <div key={fi.feature} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="text-slate-700">{fi.label}</span>
                    <span className="font-mono font-semibold text-slate-800">
                      {(fi.importance * 100).toFixed(1)}%
                    </span>
                  </div>
                  <div className="h-1.5 w-full rounded-full bg-slate-100 overflow-hidden">
                    <div
                      className="h-full rounded-full bg-teal-600"
                      style={{ width: `${Math.min(100, fi.importance * 240)}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
