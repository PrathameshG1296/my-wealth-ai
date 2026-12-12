"use client";

import React from "react";
import { formatINR } from "@/lib/api";

const PALETTE = ["#00ff9d", "#00e5ff", "#a78bfa", "#ffb020", "#38bdf8", "#f472b6", "#34d399"];

export function AllocationDonutChart({
  items,
}: {
  items: { category: string; current_value_inr: number; weight_pct: number }[];
}) {
  if (!items || items.length === 0) {
    return (
      <div className="flex h-48 items-center justify-center rounded-xl border border-dashed border-cyan-500/20 text-xs text-slate-400">
        No recorded holdings yet
      </div>
    );
  }

  const radius = 56;
  const circumference = 2 * Math.PI * radius;
  let offset = 0;

  return (
    <div className="flex flex-col sm:flex-row items-center gap-6">
      <svg viewBox="0 0 160 160" className="w-40 h-40 shrink-0" role="img" aria-label="Asset allocation chart">
        <circle cx="80" cy="80" r={radius} fill="none" stroke="rgba(255,255,255,0.06)" strokeWidth="20" />
        {items.map((item, idx) => {
          const strokeLen = (item.weight_pct / 100) * circumference;
          const seg = (
            <circle
              key={item.category}
              cx="80"
              cy="80"
              r={radius}
              fill="none"
              stroke={PALETTE[idx % PALETTE.length]}
              strokeWidth="20"
              strokeDasharray={`${strokeLen} ${circumference}`}
              strokeDashoffset={-offset}
              transform="rotate(-90 80 80)"
              className="transition-all duration-700"
            />
          );
          offset += strokeLen;
          return seg;
        })}
        <text x="80" y="76" textAnchor="middle" fill="#e6f1ff" fontSize="11" fontFamily="monospace">
          ASSETS
        </text>
        <text x="80" y="94" textAnchor="middle" fill="#00ff9d" fontSize="13" fontWeight="bold" fontFamily="monospace">
          {items.length} CAT
        </text>
      </svg>

      <div className="flex-1 w-full space-y-2">
        {items.map((item, idx) => (
          <div key={item.category} className="flex items-center justify-between text-xs border-b border-white/5 pb-1.5">
            <div className="flex items-center gap-2">
              <span
                className="w-2.5 h-2.5 rounded-full inline-block"
                style={{ backgroundColor: PALETTE[idx % PALETTE.length] }}
              />
              <span className="uppercase font-term text-slate-200">{item.category}</span>
            </div>
            <div className="text-right font-term">
              <span className="text-[#00ff9d] mr-2">{item.weight_pct}%</span>
              <span className="text-slate-400">{formatINR(item.current_value_inr)}</span>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function SipGrowthBarChart({
  schedule,
}: {
  schedule: { year: number; invested_inr: number; projected_value_inr: number }[];
}) {
  if (!schedule || schedule.length === 0) return null;
  const maxVal = Math.max(...schedule.map((s) => s.projected_value_inr), 1);

  return (
    <div className="space-y-2">
      <div className="flex items-center gap-4 text-[11px] font-term text-slate-300">
        <span className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-sm bg-cyan-400/70 inline-block" /> Invested
        </span>
        <span className="flex items-center gap-1.5">
          <span className="w-2.5 h-2.5 rounded-sm bg-[#00ff9d] inline-block" /> Est. Total Value
        </span>
      </div>
      <div className="flex items-end gap-1.5 h-44 pt-4 pb-1 px-2 rounded-xl bg-black/30 border border-emerald-500/15 overflow-x-auto">
        {schedule.map((row) => {
          const totalPct = Math.max(4, (row.projected_value_inr / maxVal) * 100);
          const invPct = Math.max(2, (row.invested_inr / maxVal) * 100);
          return (
            <div key={row.year} className="flex-1 min-w-[22px] flex flex-col items-center h-full justify-end group">
              <div className="relative w-full max-w-[28px] h-32 flex items-end justify-center">
                <div
                  className="w-full rounded-t bg-[#00ff9d]/85 transition-all duration-500 relative"
                  style={{ height: `${totalPct}%` }}
                  title={`Year ${row.year}: Est ${formatINR(row.projected_value_inr)} | Invested ${formatINR(row.invested_inr)}`}
                >
                  <div
                    className="absolute bottom-0 left-0 right-0 bg-cyan-400/80 rounded-t"
                    style={{ height: `${Math.min(100, (invPct / totalPct) * 100)}%` }}
                  />
                </div>
              </div>
              <span className="text-[10px] font-term text-slate-400 mt-1">Y{row.year}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}
