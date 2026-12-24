"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import { Building2, ChevronDown, MapPin, Search, X } from "lucide-react";
import type { Workplace } from "@/lib/types";
import { LineBadge } from "./LineBadge";

interface WorkplaceSearchComboboxProps {
  workplaces: Workplace[];
  value: string;
  onChange: (workplaceId: string) => void;
}

const QUICK_CHIPS = [
  { id: "barangaroo", label: "Barangaroo" },
  { id: "sydney-cbd", label: "CBD" },
  { id: "parramatta", label: "Parramatta" },
  { id: "liverpool", label: "Liverpool" },
  { id: "cabramatta", label: "Cabramatta" },
  { id: "macquarie-park", label: "Macquarie" },
];

export function WorkplaceSearchCombobox({
  workplaces,
  value,
  onChange,
}: WorkplaceSearchComboboxProps) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [highlightIdx, setHighlightIdx] = useState(0);
  const rootRef = useRef<HTMLDivElement | null>(null);
  const inputRef = useRef<HTMLInputElement | null>(null);

  const selected = useMemo(
    () => workplaces.find((w) => w.workplace_id === value) ?? workplaces[0] ?? null,
    [workplaces, value]
  );

  // Close dropdown when clicking outside
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (rootRef.current && !rootRef.current.contains(e.target as Node)) {
        setOpen(false);
        setQuery("");
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) {
      return workplaces.slice(0, 80);
    }
    const scored: { rank: number; item: Workplace }[] = [];
    for (const w of workplaces) {
      const name = w.workplace_name.toLowerCase();
      const station = (w.hub_station || "").toLowerCase();
      const pc = (w.postcode || "").toLowerCase();
      const region = (w.region || "").toLowerCase();
      const sector = (w.sector_focus || "").toLowerCase();

      let rank = 99;
      if (name === q || pc === q) rank = 0;
      else if (name.startsWith(q)) rank = 1;
      else if (name.includes(q)) rank = 2;
      else if (station.includes(q)) rank = 3;
      else if (pc.includes(q) || region.includes(q) || sector.includes(q)) rank = 4;

      if (rank < 99) scored.push({ rank, item: w });
    }
    scored.sort(
      (a, b) =>
        a.rank - b.rank ||
        (a.item.is_featured ? 0 : 1) - (b.item.is_featured ? 0 : 1) ||
        a.item.workplace_name.localeCompare(b.item.workplace_name)
    );
    return scored.slice(0, 80).map((s) => s.item);
  }, [workplaces, query]);

  useEffect(() => {
    setHighlightIdx(0);
  }, [query, open]);

  const selectWorkplace = (w: Workplace) => {
    onChange(w.workplace_id);
    setOpen(false);
    setQuery("");
    inputRef.current?.blur();
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (!open && (e.key === "ArrowDown" || e.key === "Enter")) {
      setOpen(true);
      return;
    }
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setHighlightIdx((prev) => Math.min(filtered.length - 1, prev + 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setHighlightIdx((prev) => Math.max(0, prev - 1));
    } else if (e.key === "Enter" && filtered[highlightIdx]) {
      e.preventDefault();
      selectWorkplace(filtered[highlightIdx]);
    } else if (e.key === "Escape") {
      setOpen(false);
      setQuery("");
      inputRef.current?.blur();
    }
  };

  return (
    <div ref={rootRef} className="space-y-2">
      <div className="flex items-center justify-between">
        <label className="flex items-center gap-1.5 text-xs font-semibold text-slate-700">
          <Building2 className="h-3.5 w-3.5 text-slate-500" />
          Workplace / Destination Area
        </label>
        <span className="font-mono text-[10px] text-slate-400">
          {workplaces.length} Sydney areas
        </span>
      </div>

      {/* Search Input */}
      <div className="relative">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
        <input
          ref={inputRef}
          type="text"
          role="combobox"
          aria-expanded={open}
          aria-autocomplete="list"
          placeholder={selected ? selected.workplace_name : "Search Cabramatta, Liverpool, 2166, CBD…"}
          value={open ? query : selected?.workplace_name ?? ""}
          onFocus={() => {
            setOpen(true);
            setQuery("");
          }}
          onChange={(e) => {
            setQuery(e.target.value);
            if (!open) setOpen(true);
          }}
          onKeyDown={handleKeyDown}
          className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-14 text-sm font-medium text-slate-900 placeholder:text-slate-400 focus:border-teal-500 focus:bg-white focus:outline-hidden focus:ring-2 focus:ring-teal-500/15"
        />
        <div className="absolute right-2 top-1/2 flex -translate-y-1/2 items-center gap-1">
          {open && query && (
            <button
              type="button"
              onClick={() => {
                setQuery("");
                inputRef.current?.focus();
              }}
              aria-label="Clear search"
              className="rounded p-0.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          )}
          <button
            type="button"
            onClick={() => {
              if (open) {
                setOpen(false);
                setQuery("");
              } else {
                setOpen(true);
                inputRef.current?.focus();
              }
            }}
            aria-label="Toggle workplace list"
            className="rounded p-0.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
          >
            <ChevronDown className={`h-4 w-4 transition ${open ? "rotate-180" : ""}`} />
          </button>
        </div>

        {/* Autocomplete Dropdown */}
        {open && (
          <div className="absolute left-0 right-0 z-40 mt-1.5 max-h-64 overflow-y-auto rounded-xl border border-slate-200 bg-white p-1.5 shadow-lg">
            {filtered.length === 0 ? (
              <div className="px-3 py-4 text-center text-xs text-slate-500">
                No Sydney suburb or hub matched &ldquo;{query}&rdquo;.
              </div>
            ) : (
              filtered.map((w, idx) => {
                const isActive = idx === highlightIdx;
                const isSelected = w.workplace_id === value;
                return (
                  <button
                    key={w.workplace_id}
                    type="button"
                    onMouseEnter={() => setHighlightIdx(idx)}
                    onClick={() => selectWorkplace(w)}
                    className={`flex w-full items-start justify-between gap-2 rounded-lg px-2.5 py-2 text-left transition ${
                      isActive
                        ? "bg-teal-50 text-teal-950"
                        : isSelected
                          ? "bg-slate-50 text-slate-900"
                          : "text-slate-700 hover:bg-slate-50"
                    }`}
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-1.5 text-xs font-semibold">
                        <span className="truncate">{w.workplace_name}</span>
                        {w.postcode && (
                          <span className="font-mono text-[10px] font-normal text-slate-400">
                            {w.postcode}
                          </span>
                        )}
                      </div>
                      <div className="flex items-center gap-1 text-[11px] text-slate-500 truncate">
                        <MapPin className="h-3 w-3 shrink-0 text-slate-400" />
                        <span className="truncate">
                          {w.hub_station}
                          {w.region ? ` · ${w.region}` : ""}
                        </span>
                      </div>
                    </div>
                    <div className="flex shrink-0 flex-wrap justify-end gap-1 pt-0.5">
                      {(w.lines ?? []).slice(0, 3).map((ln) => (
                        <LineBadge key={ln} code={ln} size="xs" />
                      ))}
                    </div>
                  </button>
                );
              })
            )}
            {filtered.length > 0 && (
              <div className="mt-1 border-t border-slate-100 px-2.5 py-1.5 text-center text-[10px] font-medium text-slate-400">
                Showing {filtered.length} of {workplaces.length.toLocaleString()} Greater Sydney suburbs — type name or postcode to filter
              </div>
            )}
          </div>
        )}
      </div>

      {/* Selected Hub Summary + Quick Chips */}
      {selected && (
        <div className="flex flex-wrap items-center gap-1 text-[11px] text-slate-500">
          <span className="truncate max-w-[190px]">{selected.hub_station}</span>
          {(selected.lines ?? []).slice(0, 4).map((ln) => (
            <LineBadge key={ln} code={ln} size="xs" />
          ))}
        </div>
      )}

      <div className="flex flex-wrap gap-1 pt-0.5">
        {QUICK_CHIPS.filter((c) => workplaces.some((w) => w.workplace_id === c.id)).map((chip) => {
          const active = value === chip.id;
          return (
            <button
              key={chip.id}
              type="button"
              onClick={() => onChange(chip.id)}
              className={`rounded-full border px-2.5 py-0.5 text-[11px] font-medium transition ${
                active
                  ? "border-teal-600 bg-teal-600 text-white"
                  : "border-slate-200 bg-white text-slate-600 hover:border-teal-400 hover:text-teal-800"
              }`}
            >
              {chip.label}
            </button>
          );
        })}
      </div>
    </div>
  );
}
