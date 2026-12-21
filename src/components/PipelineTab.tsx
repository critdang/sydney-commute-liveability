"use client";

import React, { useEffect, useState } from "react";
import {
  ArrowRight,
  CheckCircle2,
  CloudSun,
  Database,
  ExternalLink,
  FolderOpen,
  GitBranch,
  HardDrive,
  Layers,
  Server,
} from "lucide-react";
import { fetchPipelineStatus } from "@/lib/api";
import type { PipelineResponse } from "@/lib/types";

function formatBytes(bytes: number): string {
  if (!bytes || bytes <= 0) return "—";
  if (bytes >= 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  if (bytes >= 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${bytes} B`;
}

export function PipelineTab() {
  const [data, setData] = useState<PipelineResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchPipelineStatus()
      .then((res) => setData(res))
      .finally(() => setLoading(false));
  }, []);

  const layerColors = [
    {
      badge: "bg-amber-100 text-amber-800 border-amber-200",
      border: "border-amber-200/80",
      icon: "text-amber-600",
    },
    {
      badge: "bg-slate-200 text-slate-800 border-slate-300",
      border: "border-slate-300/80",
      icon: "text-slate-600",
    },
    {
      badge: "bg-teal-100 text-teal-800 border-teal-200",
      border: "border-teal-200/80",
      icon: "text-teal-600",
    },
  ];

  const lakeFiles = data?.data_lake_files ?? [];

  return (
    <div className="space-y-6">
      {/* Architecture Header Banner */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <Layers className="h-4 w-4 text-teal-600" />
              <h2 className="text-base font-bold text-slate-900">
                Medallion Data Engineering Architecture (Supabase PostGIS + dbt + Google Drive Lake)
              </h2>
            </div>
            {data?.data_provenance && (
              <div className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-800">
                <CheckCircle2 className="h-3 w-3" />
                {data.data_provenance}
              </div>
            )}
            <p className="text-xs text-slate-500 max-w-3xl">
              Live hourly pipeline streaming Transport for NSW GTFS-Realtime v2/v1, official NSW Fair Trading XLSX
              rental bonds (Sep–Nov 2026), ABS 2021 Census &amp; SEIFA SDMX REST API, and Open-Meteo/BOM Sydney weather
              into PostgreSQL/PostGIS on Supabase (<code className="font-mono text-slate-700">ap-southeast-2</code>)
              with raw/large archives persisted on Google Drive.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {data?.gdrive_root_url && (
              <a
                href={data.gdrive_root_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-xl border border-teal-200 bg-teal-50 px-3.5 py-2 text-xs font-semibold text-teal-800 transition hover:bg-teal-100"
              >
                <FolderOpen className="h-3.5 w-3.5" />
                Google Drive Data Lake
                <ExternalLink className="h-3 w-3" />
              </a>
            )}
            <a
              href="/api/py/docs"
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-slate-800"
            >
              FastAPI Swagger Docs
              <ExternalLink className="h-3.5 w-3.5" />
            </a>
          </div>
        </div>

        {/* Medallion 3-Column Visual Flow */}
        <div className="mt-5 grid grid-cols-1 gap-4 lg:grid-cols-3">
          {(data?.medallion_layers ?? []).map((layer, idx) => {
            const style = layerColors[idx] ?? layerColors[2];
            return (
              <div
                key={layer.schema}
                className={`relative rounded-2xl border bg-slate-50/70 p-4 ${style.border}`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className={`rounded-full border px-2.5 py-0.5 text-[11px] font-bold ${style.badge}`}>
                    {layer.layer}
                  </span>
                  <Database className={`h-4 w-4 ${style.icon}`} />
                </div>

                <div className="mt-3 space-y-2">
                  {layer.tables.map((t) => (
                    <div
                      key={t.name}
                      className="rounded-xl border border-slate-200/80 bg-white px-3 py-2 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <code className="font-mono font-semibold text-slate-800 text-[11px]">
                          {t.name}
                        </code>
                        <span className="font-mono text-[11px] font-bold text-teal-700 tabular-nums">
                          {t.rows.toLocaleString()} rows
                        </span>
                      </div>
                      <div className="mt-0.5 text-[11px] text-slate-500">{t.source}</div>
                    </div>
                  ))}
                </div>

                <div className="mt-3 text-[11px] font-medium text-slate-500 flex items-center justify-between">
                  <span>{layer.security}</span>
                  {idx < 2 && <ArrowRight className="hidden lg:block h-4 w-4 text-slate-400" />}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Infrastructure & Live Telemetry */}
      {data && (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-500">
              <GitBranch className="h-3.5 w-3.5 text-teal-600" />
              Orchestrator
            </div>
            <div className="mt-1.5 text-sm font-bold text-slate-900">
              {data.automation.orchestrator}
            </div>
            <div className="mt-0.5 font-mono text-[11px] text-slate-500">
              {data.automation.schedule}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-500">
              <Database className="h-3.5 w-3.5 text-teal-600" />
              Database
            </div>
            <div className="mt-1.5 text-sm font-bold text-slate-900">Supabase PostGIS</div>
            <div className="mt-0.5 text-[11px] text-slate-500">{data.automation.database}</div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-500">
              <Server className="h-3.5 w-3.5 text-teal-600" />
              Runtime Stack
            </div>
            <div className="mt-1.5 text-sm font-bold text-slate-900">Vercel Edge + FastAPI</div>
            <div className="mt-0.5 text-[11px] text-slate-500">{data.automation.hosting}</div>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
            <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-500">
              <CloudSun className="h-3.5 w-3.5 text-amber-500" />
              Live Sydney Weather
            </div>
            <div className="mt-1.5 font-mono text-sm font-bold text-slate-900">
              {data.live_weather.temp_c}°C · {data.live_weather.rainfall_mm}mm · {data.live_weather.wind_kmh} km/h
            </div>
            <div className="mt-0.5 text-[11px] text-teal-700 font-medium">
              {data.live_weather.station_name}
            </div>
          </div>
        </div>
      )}

      {/* Google Drive Bronze / Silver / Gold Data Lake Registry */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <HardDrive className="h-4 w-4 text-teal-600" />
            <h3 className="text-sm font-bold text-slate-900">
              Google Drive Bronze / Silver / Gold Data Lake{" "}
              <code className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-xs font-semibold text-teal-800">
                gold.data_lake_files
              </code>
            </h3>
          </div>
          <span className="font-mono text-[11px] text-slate-500">
            {lakeFiles.length} archived real datasets
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-left text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                <th className="pb-2">File Name</th>
                <th className="pb-2">Layer</th>
                <th className="pb-2">Source Agency</th>
                <th className="pb-2 text-right">Rows</th>
                <th className="pb-2 text-right">Size</th>
                <th className="pb-2 pl-4 text-right">Archive Link</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 tabular-nums">
              {lakeFiles.length === 0 ? (
                <tr>
                  <td colSpan={6} className="py-6 text-center text-slate-400">
                    {loading ? "Loading Google Drive Data Lake registry…" : "No archived files found."}
                  </td>
                </tr>
              ) : (
                lakeFiles.map((f) => (
                  <tr key={f.file_id} className="hover:bg-slate-50">
                    <td className="py-2.5 font-mono font-semibold text-slate-900">{f.file_name}</td>
                    <td className="py-2.5">
                      <span
                        className={`rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase ${
                          f.layer === "bronze"
                            ? "border-amber-200 bg-amber-50 text-amber-800"
                            : f.layer === "silver"
                              ? "border-slate-300 bg-slate-100 text-slate-700"
                              : "border-teal-200 bg-teal-50 text-teal-800"
                        }`}
                      >
                        {f.layer}
                      </span>
                    </td>
                    <td className="py-2.5 text-slate-600">{f.source_agency}</td>
                    <td className="py-2.5 text-right font-mono font-semibold text-slate-800">
                      {f.row_count.toLocaleString()}
                    </td>
                    <td className="py-2.5 text-right font-mono text-slate-500">
                      {formatBytes(f.size_bytes)}
                    </td>
                    <td className="py-2.5 pl-4 text-right">
                      <a
                        href={f.drive_url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 rounded-lg border border-teal-200 bg-teal-50 px-2.5 py-1 text-[11px] font-semibold text-teal-800 transition hover:bg-teal-100"
                      >
                        Open in Drive
                        <ExternalLink className="h-3 w-3" />
                      </a>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Supabase Pipeline Audit Log Table */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-bold text-slate-900">
            Live Supabase Pipeline Run Audit{" "}
            <code className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-xs font-semibold text-teal-800">
              gold.pipeline_runs
            </code>
          </h3>
          <span className="rounded-full bg-teal-50 border border-teal-200 px-2.5 py-0.5 font-mono text-[11px] font-semibold text-teal-800">
            {loading ? "Syncing…" : `Source: ${data?.data_source ?? "supabase_live"}`}
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-left text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                <th className="pb-2">Job Name</th>
                <th className="pb-2">Layer</th>
                <th className="pb-2">Status</th>
                <th className="pb-2 text-right">Rows</th>
                <th className="pb-2 text-right">dbt Tests</th>
                <th className="pb-2 text-right">Duration</th>
                <th className="pb-2 pl-4">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 tabular-nums">
              {(data?.recent_runs ?? []).map((r) => (
                <tr key={r.run_id} className="hover:bg-slate-50">
                  <td className="py-2.5 font-mono font-semibold text-slate-900">{r.pipeline_name}</td>
                  <td className="py-2.5 uppercase font-mono text-[11px] text-slate-600">{r.layer}</td>
                  <td className="py-2.5">
                    <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 border border-emerald-200 px-2 py-0.5 text-[11px] font-semibold text-emerald-700">
                      <CheckCircle2 className="h-3 w-3" />
                      {r.status}
                    </span>
                  </td>
                  <td className="py-2.5 text-right font-mono font-semibold">
                    {r.rows_processed.toLocaleString()}
                  </td>
                  <td className="py-2.5 text-right font-mono text-teal-700 font-semibold">
                    {r.dbt_tests_total > 0 ? `${r.dbt_tests_passed}/${r.dbt_tests_total}` : "—"}
                  </td>
                  <td className="py-2.5 text-right font-mono text-slate-600">{r.duration_seconds}s</td>
                  <td className="py-2.5 pl-4 text-slate-600 max-w-md">{r.notes}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
