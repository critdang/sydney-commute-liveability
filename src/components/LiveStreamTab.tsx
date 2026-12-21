"use client";

import React, { useCallback, useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Database,
  Pause,
  Play,
  Radio,
  RefreshCw,
  ShieldCheck,
  TrainFront,
} from "lucide-react";
import { fetchLiveStream, triggerStreamPulse } from "@/lib/api";
import type { LiveStreamResponse } from "@/lib/types";
import { LineBadge } from "./LineBadge";

export function LiveStreamTab() {
  const [data, setData] = useState<LiveStreamResponse | null>(null);
  const [autoStream, setAutoStream] = useState(true);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadStream = useCallback(async (persist = false) => {
    try {
      setError(null);
      const res = await fetchLiveStream(persist);
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load live GTFS-RT stream");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadStream(false);
  }, [loadStream]);

  useEffect(() => {
    if (!autoStream) return;
    const id = setInterval(() => {
      void loadStream(false);
    }, 20000);
    return () => clearInterval(id);
  }, [autoStream, loadStream]);

  const handleSyncPulse = async () => {
    setSyncing(true);
    setError(null);
    try {
      const res = await triggerStreamPulse();
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Stream pulse sync failed");
    } finally {
      setSyncing(false);
    }
  };

  const summary = data?.summary;
  const isLive = data?.streaming_live ?? false;

  return (
    <div className="space-y-6">
      {/* Live Stream Control Banner */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span
                className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-bold ${
                  isLive
                    ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                    : "border-amber-200 bg-amber-50 text-amber-800"
                }`}
              >
                <span
                  className={`h-2 w-2 rounded-full ${
                    isLive ? "bg-emerald-500 animate-pulse" : "bg-amber-500"
                  }`}
                />
                {isLive ? "LIVE GTFS-RT STREAM" : "ARCHIVE FALLBACK"}
              </span>
              <h2 className="text-base font-bold text-slate-900">
                Real-Time Transport for NSW Protobuf Telemetry
              </h2>
            </div>
            <p className="text-xs text-slate-500">
              Directly decodes live{" "}
              <code className="rounded bg-slate-100 px-1 py-0.5 font-mono text-[11px] text-slate-700">
                api.transport.nsw.gov.au
              </code>{" "}
              GTFS-Realtime feeds across Sydney Trains, Metro, Light Rail, Buses &amp; Alerts.
              {data?.feed_timestamp_sydney && (
                <span className="ml-2 font-mono text-slate-700">
                  Feed: {data.feed_timestamp_sydney}
                </span>
              )}
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setAutoStream((prev) => !prev)}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-2 text-xs font-semibold transition ${
                autoStream
                  ? "border-teal-600 bg-teal-50 text-teal-800 hover:bg-teal-100"
                  : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              {autoStream ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
              {autoStream ? "Pause Auto-Stream (20s)" : "Resume Auto-Stream (20s)"}
            </button>

            <button
              type="button"
              onClick={() => void handleSyncPulse()}
              disabled={syncing}
              className="inline-flex items-center gap-1.5 rounded-xl bg-slate-900 px-3.5 py-2 text-xs font-semibold text-white transition hover:bg-slate-800 disabled:opacity-60"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${syncing ? "animate-spin" : ""}`} />
              {syncing ? "Syncing to Supabase…" : "Sync Stream to Supabase Now"}
            </button>
          </div>
        </div>

        {/* Persistence receipt pill */}
        {data?.persistence?.persisted && (
          <div className="mt-3 inline-flex items-center gap-1.5 rounded-lg border border-emerald-200 bg-emerald-50/70 px-3 py-1.5 text-xs text-emerald-800">
            <CheckCircle2 className="h-3.5 w-3.5" />
            <span>
              Synced live batch to Supabase:{" "}
              <strong className="font-mono">{data.persistence.trips_inserted ?? 0}</strong> trip-stop updates &amp;{" "}
              <strong className="font-mono">{data.persistence.alerts_upserted ?? 0}</strong> active alerts.
            </span>
          </div>
        )}

        {error && (
          <div className="mt-3 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
            {error}
          </div>
        )}
      </div>

      {/* 4 Hero Live Network KPIs */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-500">
            <TrainFront className="h-3.5 w-3.5 text-teal-600" />
            Active Vehicles Streaming
          </div>
          <div className="mt-1 font-mono text-2xl font-extrabold text-slate-900 tabular-nums">
            {loading ? "…" : (summary?.active_trips ?? 0).toLocaleString()}
          </div>
          <div className="text-[11px] text-slate-500">
            {(summary?.active_observations ?? 0).toLocaleString()} live stop-time updates
          </div>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-500">
            <ShieldCheck className="h-3.5 w-3.5 text-emerald-600" />
            Network On-Time (&lt;5m)
          </div>
          <div className="mt-1 font-mono text-2xl font-extrabold text-teal-700 tabular-nums">
            {loading ? "…" : `${(summary?.network_on_time_pct ?? 0).toFixed(1)}%`}
          </div>
          <div className="text-[11px] text-slate-500">Official TfNSW 5-minute threshold</div>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-500">
            <Activity className="h-3.5 w-3.5 text-rose-500" />
            Max Active Delay
          </div>
          <div className="mt-1 font-mono text-2xl font-extrabold text-rose-600 tabular-nums">
            {loading ? "…" : `+${(summary?.max_delay_mins ?? 0).toFixed(1)}m`}
          </div>
          <div className="text-[11px] text-slate-500">Worst live trip right now</div>
        </div>

        <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-slate-500">
            <AlertTriangle className="h-3.5 w-3.5 text-amber-500" />
            Active TfNSW Alerts
          </div>
          <div className="mt-1 font-mono text-2xl font-extrabold text-slate-900 tabular-nums">
            {loading ? "…" : summary?.active_alerts ?? 0}
          </div>
          <div className="text-[11px] text-slate-500">Disruptions, diversions &amp; trackwork</div>
        </div>
      </div>

      {/* 13-Line Real-Time Telemetry Grid */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Radio className="h-4 w-4 text-emerald-600" />
            <h3 className="text-sm font-bold text-slate-900">
              13-Line Real-Time Network Telemetry (Trains, Metro, Light Rail &amp; Buses)
            </h3>
          </div>
          <span className="font-mono text-[11px] text-slate-500">
            {data?.cached ? "15s micro-cache" : "fresh protobuf decode"}
          </span>
        </div>

        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-5">
          {(data?.lines ?? []).map((line) => (
            <div
              key={line.line_code}
              className="rounded-xl border border-slate-200/80 bg-slate-50/70 p-3 space-y-2"
            >
              <div className="flex items-center justify-between gap-1">
                <LineBadge code={line.line_code} colorHex={line.color_hex} size="sm" />
                <span className="font-mono text-xs font-bold text-teal-700 tabular-nums">
                  {line.on_time_pct.toFixed(1)}%
                </span>
              </div>
              <div className="text-xs font-semibold text-slate-800 truncate">{line.line_name}</div>
              <div className="grid grid-cols-2 gap-1 text-[11px] text-slate-600 tabular-nums border-t border-slate-200/70 pt-2">
                <div>
                  <span className="text-slate-400">Trips </span>
                  <strong className="font-mono text-slate-800">{line.active_trips}</strong>
                </div>
                <div className="text-right">
                  <span className="text-slate-400">Avg </span>
                  <strong className="font-mono text-slate-800">{line.avg_delay_mins.toFixed(1)}m</strong>
                </div>
                <div>
                  <span className="text-slate-400">Obs </span>
                  <span className="font-mono">{line.observations}</span>
                </div>
                <div className="text-right">
                  <span className="text-slate-400">Max </span>
                  <strong
                    className={`font-mono ${
                      line.max_delay_mins >= 5 ? "text-rose-600" : "text-slate-700"
                    }`}
                  >
                    {line.max_delay_mins.toFixed(1)}m
                  </strong>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Bottom 2-Column Live Feed: Delayed Trips + Active Service Alerts */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* Top 25 Delayed Trips */}
        <div className="xl:col-span-7 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-900">
              Top 25 Most-Delayed Live Trips Right Now
            </h3>
            <span className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-500">
              <Database className="h-3 w-3 text-teal-600" />
              Real GTFS-RT Stop Names
            </span>
          </div>

          <div className="overflow-x-auto max-h-[420px] overflow-y-auto">
            <table className="w-full text-xs">
              <thead className="sticky top-0 bg-white">
                <tr className="border-b border-slate-200 text-left text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                  <th className="pb-2">Line</th>
                  <th className="pb-2">Trip ID</th>
                  <th className="pb-2">Current / Next Stop</th>
                  <th className="pb-2 text-right">Time</th>
                  <th className="pb-2 text-right">Delay</th>
                  <th className="pb-2 pl-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 tabular-nums">
                {(data?.top_delayed_trips ?? []).length === 0 ? (
                  <tr>
                    <td colSpan={6} className="py-8 text-center text-slate-400">
                      {loading ? "Decoding live TfNSW protobuf streams…" : "No live trips available right now."}
                    </td>
                  </tr>
                ) : (
                  (data?.top_delayed_trips ?? []).map((t) => (
                    <tr key={t.trip_id} className="hover:bg-slate-50">
                      <td className="py-2">
                        <LineBadge code={t.line_code} colorHex={t.color_hex} size="xs" />
                      </td>
                      <td className="py-2 font-mono text-[11px] text-slate-600 max-w-[120px] truncate">
                        {t.trip_id}
                      </td>
                      <td className="py-2 font-medium text-slate-800 max-w-[190px] truncate">
                        {t.stop_name}
                      </td>
                      <td className="py-2 text-right font-mono text-slate-600">{t.scheduled_sydney}</td>
                      <td
                        className={`py-2 text-right font-mono font-bold ${
                          t.delay_mins >= 5
                            ? "text-rose-600"
                            : t.delay_mins >= 1.5
                              ? "text-amber-600"
                              : "text-teal-700"
                        }`}
                      >
                        +{t.delay_mins.toFixed(1)}m
                      </td>
                      <td className="py-2 pl-3">
                        <span
                          className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                            t.is_cancelled || t.delay_mins >= 5
                              ? "bg-rose-50 text-rose-700 border border-rose-200"
                              : t.delay_mins >= 1.5
                                ? "bg-amber-50 text-amber-700 border border-amber-200"
                                : "bg-emerald-50 text-emerald-700 border border-emerald-200"
                          }`}
                        >
                          {t.status}
                        </span>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Active TfNSW Corridor Alerts */}
        <div className="xl:col-span-5 rounded-2xl border border-slate-200 bg-white p-5 shadow-xs space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-900">
              Active TfNSW Service Alerts
            </h3>
            <span className="font-mono text-[11px] text-slate-500">
              {(data?.alerts ?? []).length} shown
            </span>
          </div>

          <div className="space-y-2.5 max-h-[420px] overflow-y-auto pr-1">
            {(data?.alerts ?? []).length === 0 ? (
              <div className="py-8 text-center text-xs text-slate-400">
                No active corridor alerts reported.
              </div>
            ) : (
              (data?.alerts ?? []).map((al) => (
                <div
                  key={al.alert_id}
                  className="rounded-xl border border-slate-200/80 bg-slate-50/70 p-3 text-xs space-y-1.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <LineBadge code={al.line_code} size="xs" />
                    <span className="rounded bg-slate-200/80 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-slate-700">
                      {al.effect.replace(/_/g, " ")}
                    </span>
                  </div>
                  <p className="text-slate-700 leading-relaxed">{al.header_text}</p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
