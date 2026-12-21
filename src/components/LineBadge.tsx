"use client";

import React from "react";

const FALLBACK_COLORS: Record<string, string> = {
  T1: "#F99D1C",
  T2: "#0098CD",
  T3: "#F37021",
  T4: "#005AA3",
  T5: "#C4258F",
  T7: "#6F818E",
  T8: "#00954C",
  T9: "#D11F2F",
  M1: "#168388",
  L1: "#BE1622",
  L2: "#E4022D",
  L3: "#781140",
  BUS: "#00B5EF",
};

interface LineBadgeProps {
  code: string;
  colorHex?: string;
  size?: "xs" | "sm" | "md";
}

export function LineBadge({ code, colorHex, size = "sm" }: LineBadgeProps) {
  const bg = colorHex || FALLBACK_COLORS[code] || "#334155";
  const dims =
    size === "xs"
      ? "px-1.5 py-0.5 text-[10px]"
      : size === "md"
        ? "px-2.5 py-1 text-xs"
        : "px-2 py-0.5 text-[11px]";

  return (
    <span
      className={`inline-flex items-center justify-center rounded-md font-bold tracking-tight text-white shadow-xs ${dims}`}
      style={{ backgroundColor: bg }}
    >
      {code}
    </span>
  );
}
