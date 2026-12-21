"use client";

import React from "react";
import type { ShapItem } from "@/lib/types";

interface ShapWaterfallProps {
  items: ShapItem[];
  baseValue: number;
  finalValue: number;
  unit: string;
  mode: "score" | "delay";
  title?: string;
}

export function ShapWaterfall({
  items,
  baseValue,
  finalValue,
  unit,
  mode,
  title,
}: ShapWaterfallProps) {
  const maxAbs = Math.max(1.0, ...items.map((i) => Math.abs(i.contribution)));

  return (
    <div className="space-y-3">
      {title && (
        <div className="flex items-center justify-between gap-2">
          <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            {title}
          </h4>
          <span className="font-mono text-[11px] text-slate-500 tabular-nums">
            Base {baseValue.toFixed(1)}
            {unit} →{" "}
            <strong className="text-slate-900">
              {finalValue.toFixed(1)}
              {unit}
            </strong>
          </span>
        </div>
      )}

      <div className="space-y-2.5">
        {items.map((item) => {
          const isPos = item.contribution >= 0;
          // For suburb score, positive = good (teal). For delay minutes, positive = worse delay (rose).
          const isFavorable = mode === "score" ? isPos : !isPos;
          const barPct = Math.min(100, Math.max(4, (Math.abs(item.contribution) / maxAbs) * 100));

          return (
            <div key={item.feature} className="space-y-1">
              <div className="flex items-baseline justify-between gap-2 text-xs">
                <div className="min-w-0 truncate">
                  <span className="font-medium text-slate-800">{item.label}</span>
                  <span className="ml-1.5 text-[11px] text-slate-500">
                    {item.feature_value}
                  </span>
                </div>
                <span
                  className={`shrink-0 font-mono text-xs font-semibold tabular-nums ${
                    isFavorable ? "text-teal-700" : "text-rose-600"
                  }`}
                >
                  {isPos ? "+" : ""}
                  {item.contribution.toFixed(2)}
                  {unit}
                </span>
              </div>

              <div className="grid grid-cols-2 items-center gap-0.5 h-2 rounded-full bg-slate-100 overflow-hidden">
                <div className="flex justify-end h-full">
                  {!isPos && (
                    <div
                      className={`h-full rounded-l-full transition-all duration-300 ${
                        isFavorable ? "bg-teal-500" : "bg-rose-500"
                      }`}
                      style={{ width: `${barPct}%` }}
                    />
                  )}
                </div>
                <div className="flex justify-start h-full border-l border-slate-300">
                  {isPos && (
                    <div
                      className={`h-full rounded-r-full transition-all duration-300 ${
                        isFavorable ? "bg-teal-500" : "bg-rose-500"
                      }`}
                      style={{ width: `${barPct}%` }}
                    />
                  )}
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
