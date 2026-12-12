"use client";

import React, { useEffect, useState } from "react";
import {
  Search,
  Layers,
  ShieldAlert,
  CheckCircle2,
  AlertTriangle,
  Calculator,
  Upload,
  Volume2,
} from "lucide-react";
import { apiRequest, formatINR } from "@/lib/api";
import { LanguageCode } from "@/lib/i18n";
import { speakText } from "@/lib/voice";

interface CategoryMeta {
  id: string;
  group: "mutual_funds" | "other";
  name: string;
  name_en: string;
  risk_level: string;
  min_horizon_years: number;
  sebi_rule: string;
  tax_rule: string;
}

const LABELS: Record<LanguageCode, Record<string, string>> = {
  hi: {
    mfGroupTitle: "म्यूचुअल फंड श्रेणियाँ (Mutual Funds — 12)",
    otherGroupTitle: "अन्य निवेश श्रेणियाँ (Other Investments — 10)",
    researchBtn: "रिसर्च करें (RESEARCH)",
    monthlySip: "मासिक SIP (₹)",
    lumpSum: "एकमुश्त राशि / Lump Sum (₹)",
    horizon: "समय अवधि (वर्ष)",
    calcAndResearch: "रिसर्च व व्यक्तिगत गणना चलाएं",
    suitabilityTitle: "आपकी व्यक्तिगत उपयुक्तता जांच",
    candidatesTitle: "रैंक किए गए वास्तविक निवेश विकल्प (स्रोत और तिथि सहित)",
    unsuitableTitle: "महंगे या अनुपयुक्त विकल्प (सावधानी)",
    holdingsTitle: "कंपनी-वार होल्डिंग्स, लुक-थ्रू निवेश और ओवरलैप",
    importHint: "आधिकारिक AMC मासिक पोर्टफोलियो CSV अपलोड/पेस्ट करें (company_name,symbol,market_cap_bucket,sector,allocation_pct)",
    calcTitle: "व्यक्तिगत निवेश कैलकुलेटर (केवल गणितीय अनुमान — गारंटी नहीं)",
  },
  mr: {
    mfGroupTitle: "म्युच्युअल फंड श्रेणी (Mutual Funds — 12)",
    otherGroupTitle: "इतर गुंतवणूक पर्याय (Other Investments — 10)",
    researchBtn: "संशोधन करा (RESEARCH)",
    monthlySip: "मासिक SIP (₹)",
    lumpSum: "एक रकमी गुंतवणूक / Lump Sum (₹)",
    horizon: "कालावधी (वर्षे)",
    calcAndResearch: "संशोधन व वैयक्तिक गणना चालवा",
    suitabilityTitle: "तुमची वैयक्तिक उपयुक्तता तपासणी",
    candidatesTitle: "रँक केलेले वास्तविक पर्याय (स्रोत व तारखेसह)",
    unsuitableTitle: "महागडे किंवा अयोग्य पर्याय (सावधानता)",
    holdingsTitle: "कंपनीनिहाय होल्डिंग्स, लुक-थ्रू गुंतवणूक आणि ओव्हरलॅप",
    importHint: "अधिकृत AMC मासिक पोर्टफोलिओ CSV पेस्ट करा (company_name,symbol,market_cap_bucket,sector,allocation_pct)",
    calcTitle: "वैयक्तिक गुंतवणूक कॅल्क्युलेटर (फक्त गणिताचा अंदाज — हमी नाही)",
  },
  en: {
    mfGroupTitle: "MUTUAL FUNDS (12 Categories)",
    otherGroupTitle: "OTHER INVESTMENTS (10 Categories)",
    researchBtn: "RESEARCH",
    monthlySip: "Monthly SIP (₹)",
    lumpSum: "Lump Sum (₹)",
    horizon: "Horizon (Years)",
    calcAndResearch: "Run Category Research & Calculator",
    suitabilityTitle: "Personal Financial Suitability Check",
    candidatesTitle: "Ranked Real Investment Candidates (Verified Sources & Dates)",
    unsuitableTitle: "Unsuitable or Costly Options to Watch Out For",
    holdingsTitle: "Company-Wise Allocation, Look-Through Exposure & Overlap",
    importHint: "Import Official AMC Monthly Portfolio CSV (company_name,symbol,market_cap_bucket,sector,allocation_pct)",
    calcTitle: "Personal Investment Calculator (Assumptions Only — Never Guarantees)",
  },
};

export function CategoryResearchHub({ language }: { language: LanguageCode }) {
  const lbl = LABELS[language];
  const [categories, setCategories] = useState<CategoryMeta[]>([]);
  const [selectedId, setSelectedId] = useState<string>("multi_cap");
  const [monthlySip, setMonthlySip] = useState<number>(5000);
  const [lumpSum, setLumpSum] = useState<number>(50000);
  const [horizon, setHorizon] = useState<number>(7);
  const [loading, setLoading] = useState<boolean>(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string>("");

  // Optional AMC disclosure importer state
  const [importCode, setImportCode] = useState<string>("");
  const [importSource, setImportSource] = useState<string>("https://www.amfiindia.com");
  const [importDate, setImportDate] = useState<string>(new Date().toISOString().slice(0, 10));
  const [importCsv, setImportCsv] = useState<string>("");
  const [importMsg, setImportMsg] = useState<string>("");

  useEffect(() => {
    apiRequest<{ categories: CategoryMeta[] }>(`/api/categories?lang=${language}`)
      .then((d) => setCategories(d.categories || []))
      .catch(() => { });
  }, [language]);

  const runResearch = async (catId = selectedId) => {
    setSelectedId(catId);
    setLoading(true);
    setError("");
    try {
      const res = await apiRequest<any>(`/api/categories/${encodeURIComponent(catId)}/research`, {
        method: "POST",
        body: JSON.stringify({
          monthly_amount_inr: Number(monthlySip),
          lump_sum_inr: Number(lumpSum),
          horizon_years: Number(horizon),
          language,
        }),
      });
      setResult(res);
      if (res?.candidates?.[0]?.code) {
        setImportCode(String(res.candidates[0].code));
      }
    } catch (err: any) {
      setError(err.message || "Category research failed");
    } finally {
      setLoading(false);
    }
  };

  const handleImportHoldings = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!importCode.trim() || !importCsv.trim()) return;
    setImportMsg("");
    try {
      const res = await apiRequest<any>(`/api/categories/mutual-funds/${encodeURIComponent(importCode.trim())}/holdings-import`, {
        method: "POST",
        body: JSON.stringify({
          source_url: importSource,
          disclosure_date: importDate,
          csv_text: importCsv,
        }),
      });
      setImportMsg(`Imported ${res.imported_count} verified holdings for scheme ${res.scheme_code}. Refreshing research...`);
      await runResearch(selectedId);
    } catch (err: any) {
      setImportMsg(err.message || "Import failed");
    }
  };

  const mfCats = categories.filter((c) => c.group === "mutual_funds");
  const otherCats = categories.filter((c) => c.group === "other");

  return (
    <div className="space-y-6">
      {/* Category Selector Grid */}
      <div className="glass-panel rounded-2xl p-5 space-y-5">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <div className="flex items-center gap-2 text-[#00ff9d] font-bold text-sm">
            <Layers className="w-5 h-5" />
            <span>MY WEALTH AI — CATEGORY-FIRST INVESTMENT RESEARCH</span>
          </div>
          <span className="text-[11px] font-term text-cyan-300">
            22 REAL CATEGORIES • ZERO FABRICATED HOLDINGS • NEVER AUTO-TRADES
          </span>
        </div>

        {/* Mutual Funds (12) */}
        <div className="space-y-2.5">
          <h3 className="text-xs font-term text-[#00ff9d] uppercase tracking-wider">{lbl.mfGroupTitle}</h3>
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-6 gap-2.5">
            {mfCats.map((c) => {
              const active = selectedId === c.id;
              return (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => runResearch(c.id)}
                  className={`p-3 rounded-xl border text-left transition flex flex-col justify-between gap-2 cursor-pointer ${active
                      ? "border-[#00ff9d] bg-[#00ff9d]/15 shadow-[0_0_16px_rgba(0,255,157,0.18)]"
                      : "border-white/10 bg-black/35 hover:border-cyan-400/45"
                    }`}
                >
                  <div>
                    <div className="text-xs font-bold text-white leading-snug">{c.name}</div>
                    <div className="text-[10px] text-slate-400 mt-0.5">{c.risk_level}</div>
                  </div>
                  <div className="text-[10px] font-term text-[#00ff9d] flex items-center gap-1">
                    <Search className="w-3 h-3" /> {lbl.researchBtn}
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        {/* Other Investments (10) */}
        <div className="space-y-2.5">
          <h3 className="text-xs font-term text-cyan-300 uppercase tracking-wider">{lbl.otherGroupTitle}</h3>
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-2.5">
            {otherCats.map((c) => {
              const active = selectedId === c.id;
              return (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => runResearch(c.id)}
                  className={`p-3 rounded-xl border text-left transition flex flex-col justify-between gap-2 cursor-pointer ${active
                      ? "border-[#00e5ff] bg-[#00e5ff]/15 shadow-[0_0_16px_rgba(0,229,255,0.18)]"
                      : "border-white/10 bg-black/35 hover:border-[#00ff9d]/45"
                    }`}
                >
                  <div>
                    <div className="text-xs font-bold text-white leading-snug">{c.name}</div>
                    <div className="text-[10px] text-slate-400 mt-0.5">{c.risk_level}</div>
                  </div>
                  <div className="text-[10px] font-term text-cyan-300 flex items-center gap-1">
                    <Search className="w-3 h-3" /> {lbl.researchBtn}
                  </div>
                </button>
              );
            })}
          </div>
        </div>

        {/* Personal Investment Calculator Inputs */}
        <div className="pt-3 border-t border-white/10 grid grid-cols-1 sm:grid-cols-4 gap-3 items-end">
          <div>
            <label className="block text-xs text-slate-300 mb-1">{lbl.monthlySip}</label>
            <input
              type="number"
              min="0"
              value={monthlySip}
              onChange={(e) => setMonthlySip(Number(e.target.value))}
              className="w-full rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-xs text-white font-term"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1">{lbl.lumpSum}</label>
            <input
              type="number"
              min="0"
              value={lumpSum}
              onChange={(e) => setLumpSum(Number(e.target.value))}
              className="w-full rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-xs text-white font-term"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1">{lbl.horizon}</label>
            <input
              type="number"
              min="1"
              max="50"
              value={horizon}
              onChange={(e) => setHorizon(Number(e.target.value))}
              className="w-full rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-xs text-white font-term"
            />
          </div>
          <button
            type="button"
            disabled={loading}
            onClick={() => runResearch(selectedId)}
            className="py-2.5 px-4 rounded-xl bg-[#00ff9d] text-[#040812] font-bold text-xs hover:bg-[#33ffb0] cursor-pointer"
          >
            {loading ? "Researching Live Sources..." : lbl.calcAndResearch}
          </button>
        </div>
      </div>

      {error && (
        <div className="p-3 rounded-xl bg-rose-500/15 border border-rose-400/40 text-xs text-rose-200">{error}</div>
      )}

      {/* Research Results Workspace */}
      {result && (
        <div className="space-y-5">
          {/* Header: SEBI Rule, Tax, Units vs Stocks Explanation */}
          <div className="glass-panel rounded-2xl p-5 space-y-3">
            <div className="flex items-center justify-between flex-wrap gap-2">
              <div>
                <div className="text-[11px] font-term text-cyan-300">
                  {result.category.group.toUpperCase()} • {result.data_status}
                </div>
                <h2 className="text-xl font-bold text-white">{result.category.name}</h2>
              </div>
              <button
                type="button"
                onClick={() =>
                  speakText(
                    `${result.category.name}. ${result.category.sebi_rule}. ${result.units_vs_stocks_explanation || ""}`,
                    language
                  )
                }
                className="px-3 py-1.5 rounded-lg bg-cyan-500/15 border border-cyan-400/40 text-cyan-200 text-xs flex items-center gap-1.5 cursor-pointer"
              >
                <Volume2 className="w-3.5 h-3.5" /> Listen
              </button>
            </div>

            <div className="p-3.5 rounded-xl bg-black/40 border border-[#00ff9d]/25 text-xs text-slate-200 space-y-1.5">
              <div><strong className="text-[#00ff9d]">SEBI / Structure Rule:</strong> {result.category.sebi_rule}</div>
              <div><strong className="text-cyan-300">Taxation:</strong> {result.category.tax_rule}</div>
              {result.units_vs_stocks_explanation && (
                <div className="text-amber-200 pt-1">{result.units_vs_stocks_explanation}</div>
              )}
            </div>

            {/* Personal Suitability */}
            <div className={`p-3.5 rounded-xl border text-xs space-y-1 ${result.personal_suitability?.is_suitable ? "bg-emerald-500/10 border-emerald-400/30" : "bg-amber-500/10 border-amber-400/35"}`}>
              <div className="font-bold flex items-center gap-1.5 text-white">
                {result.personal_suitability?.is_suitable ? (
                  <CheckCircle2 className="w-4 h-4 text-[#00ff9d]" />
                ) : (
                  <AlertTriangle className="w-4 h-4 text-amber-300" />
                )}
                {lbl.suitabilityTitle}
              </div>
              {(result.personal_suitability?.warnings || []).length === 0 ? (
                <div className="text-slate-200">Compatible with your recorded financial profile and horizon.</div>
              ) : (
                (result.personal_suitability?.warnings || []).map((w: string, i: number) => (
                  <div key={i} className="text-amber-200">• {w}</div>
                ))
              )}
            </div>
          </div>

          {/* Ranked Real Candidates */}
          <div className="glass-panel rounded-2xl p-5 space-y-3">
            <h3 className="text-sm font-bold text-[#00ff9d]">{lbl.candidatesTitle}</h3>
            {result.data_status === "DATA_UNAVAILABLE" || (result.candidates || []).length === 0 ? (
              <div className="p-4 rounded-xl bg-rose-500/15 border border-rose-400/40 text-xs text-rose-200">
                DATA UNAVAILABLE — Live official feed could not be reached or returned zero verified products in this category. Zero synthetic candidates were created.
              </div>
            ) : (
              <div className="space-y-3">
                {result.candidates.map((cand: any) => (
                  <div key={cand.code} className="p-4 rounded-xl bg-black/40 border border-white/10 space-y-2 text-xs">
                    <div className="flex items-start justify-between flex-wrap gap-2">
                      <div>
                        <span className="px-2 py-0.5 rounded bg-[#00ff9d]/15 text-[#00ff9d] font-term mr-2">
                          Rank #{cand.rank}
                        </span>
                        <strong className="text-white text-sm">{cand.name}</strong>
                        <div className="text-[11px] font-term text-slate-400 mt-0.5">
                          Code: {cand.code} {cand.amc ? `• ${cand.amc}` : ""} {cand.plan_type ? `• ${cand.plan_type} / ${cand.option_type}` : ""}
                        </div>
                      </div>
                      <div className="text-right font-term">
                        {cand.nav_inr !== undefined && (
                          <div className="text-[#00ff9d] font-bold">NAV: {formatINR(cand.nav_inr)} ({cand.nav_date})</div>
                        )}
                        {cand.price_inr !== undefined && (
                          <div className="text-[#00ff9d] font-bold">Price: {formatINR(cand.price_inr)}</div>
                        )}
                        {cand.indicative_rate_pct !== undefined && (
                          <div className="text-[#00ff9d] font-bold">Indicative Rate: {cand.indicative_rate_pct}% p.a.</div>
                        )}
                      </div>
                    </div>

                    <div className="flex flex-wrap gap-4 font-term text-[11px] text-cyan-200">
                      {cand.cagr_1y_pct !== undefined && <span>1Y: {cand.cagr_1y_pct ?? "N/A"}%</span>}
                      {cand.cagr_3y_pct !== undefined && <span>3Y: {cand.cagr_3y_pct ?? "N/A"}%</span>}
                      {cand.cagr_5y_pct !== undefined && <span>5Y: {cand.cagr_5y_pct ?? "N/A"}%</span>}
                      {cand.sharpe_ratio !== undefined && <span>Sharpe: {cand.sharpe_ratio ?? "N/A"}</span>}
                      {cand.max_drawdown_pct !== undefined && <span>MaxDD: {cand.max_drawdown_pct ?? "N/A"}%</span>}
                      {cand.pe_ratio !== undefined && <span>P/E: {cand.pe_ratio ?? "N/A"}x</span>}
                      {cand.roe_pct !== undefined && <span>ROE: {cand.roe_pct ?? "N/A"}%</span>}
                      {cand.expense_ratio && <span>TER: {cand.expense_ratio}</span>}
                    </div>

                    <div className="text-emerald-200/90"><strong>Why consider:</strong> {cand.why_consider}</div>
                    <div className="text-amber-200/90"><strong>Weaknesses / Caution:</strong> {cand.weaknesses}</div>
                    <div className="text-[10px] font-term text-slate-400 flex items-center gap-2">
                      <span>Source: {cand.source_url}</span>
                      <span>• Data Date: {cand.data_date}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}

            {(result.unsuitable_or_risky_options || []).length > 0 && (
              <div className="pt-2 space-y-1.5">
                <div className="text-xs font-bold text-rose-300 flex items-center gap-1.5">
                  <ShieldAlert className="w-4 h-4" /> {lbl.unsuitableTitle}
                </div>
                {result.unsuitable_or_risky_options.map((u: any) => (
                  <div key={u.code} className="p-2.5 rounded-lg bg-rose-500/10 border border-rose-400/25 text-xs text-slate-200">
                    <strong>{u.name} ({u.code}):</strong> {u.reason}
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Underlying Company Holdings, Look-Through Exposure & Overlap */}
          {result.underlying_holdings_and_overlap?.status !== "NOT_APPLICABLE" && (
            <div className="glass-panel rounded-2xl p-5 space-y-4">
              <h3 className="text-sm font-bold text-cyan-300">{lbl.holdingsTitle}</h3>
              {result.underlying_holdings_and_overlap?.status === "DATA_UNAVAILABLE" ? (
                <div className="p-3.5 rounded-xl bg-amber-500/10 border border-amber-400/35 text-xs text-amber-200">
                  {result.underlying_holdings_and_overlap.message}
                </div>
              ) : (
                <div className="space-y-4 text-xs">
                  {/* Multi Cap SEBI 25/25/25 Compliance */}
                  {Object.keys(result.underlying_holdings_and_overlap.multi_cap_sebi_check || {}).length > 0 && (
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                      {Object.entries(result.underlying_holdings_and_overlap.multi_cap_sebi_check).map(([sc, info]: any) => (
                        <div key={sc} className="p-3 rounded-xl bg-black/40 border border-white/10 font-term">
                          <div className="font-bold text-white">Scheme #{sc} Market-Cap Split</div>
                          <div>Large: {info.large_cap_pct}% | Mid: {info.mid_cap_pct}% | Small: {info.small_cap_pct}%</div>
                          {selectedId === "multi_cap" && (
                            <div className={info.meets_sebi_25_25_25_rule ? "text-[#00ff9d]" : "text-rose-400"}>
                              SEBI 25/25/25 Multi Cap Rule: {info.meets_sebi_25_25_25_rule ? "COMPLIANT" : "CHECK ALLOCATION"}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}

                  {/* Look-Through Exposure Table */}
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-[11px] font-term">
                      <thead>
                        <tr className="border-b border-white/10 text-cyan-300">
                          <th className="py-1.5 pr-3">Company</th>
                          <th className="py-1.5 pr-3">Bucket</th>
                          <th className="py-1.5 pr-3">Avg Weight</th>
                          <th className="py-1.5 pr-3">Look-Through Exposure (₹)</th>
                          <th className="py-1.5">Overlap Funds</th>
                        </tr>
                      </thead>
                      <tbody>
                        {(result.underlying_holdings_and_overlap.look_through_exposure || []).map((row: any, i: number) => (
                          <tr key={i} className="border-b border-white/5 text-slate-200">
                            <td className="py-1.5 pr-3">{row.company_name}</td>
                            <td className="py-1.5 pr-3">{row.market_cap_bucket}</td>
                            <td className="py-1.5 pr-3">{row.average_allocation_pct}%</td>
                            <td className="py-1.5 pr-3 text-[#00ff9d]">{formatINR(row.estimated_lookthrough_inr)}</td>
                            <td className="py-1.5">{row.held_in_schemes_count} scheme(s)</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}

              {/* Official AMC Disclosure CSV Importer */}
              <details className="p-3 rounded-xl bg-black/30 border border-white/10 text-xs">
                <summary className="cursor-pointer font-bold text-slate-200 flex items-center gap-1.5">
                  <Upload className="w-3.5 h-3.5 text-[#00ff9d]" /> {lbl.importHint}
                </summary>
                <form onSubmit={handleImportHoldings} className="space-y-2.5 pt-3">
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
                    <input value={importCode} onChange={(e) => setImportCode(e.target.value)} placeholder="AMFI Scheme Code" className="rounded-lg bg-black/60 border border-white/15 px-2.5 py-1.5 font-term" required />
                    <input value={importSource} onChange={(e) => setImportSource(e.target.value)} placeholder="Official AMC Factsheet URL" className="rounded-lg bg-black/60 border border-white/15 px-2.5 py-1.5 font-term" required />
                    <input value={importDate} onChange={(e) => setImportDate(e.target.value)} placeholder="Disclosure Date (YYYY-MM-DD)" className="rounded-lg bg-black/60 border border-white/15 px-2.5 py-1.5 font-term" required />
                  </div>
                  <textarea
                    rows={3}
                    value={importCsv}
                    onChange={(e) => setImportCsv(e.target.value)}
                    placeholder={"company_name,symbol,market_cap_bucket,sector,allocation_pct\nHDFC Bank Ltd,HDFCBANK,Large Cap,Banking,4.5"}
                    className="w-full rounded-lg bg-black/60 border border-white/15 p-2.5 font-term text-[11px]"
                  />
                  <button type="submit" className="px-4 py-1.5 rounded-lg bg-[#00ff9d] text-[#040812] font-bold cursor-pointer">
                    Save Verified AMC Disclosure
                  </button>
                  {importMsg && <div className="text-[#00ff9d]">{importMsg}</div>}
                </form>
              </details>
            </div>
          )}

          {/* Personal Investment Calculator Output (SIP & Lump Sum Scenarios) */}
          <div className="glass-panel rounded-2xl p-5 space-y-4">
            <h3 className="text-sm font-bold text-[#00ff9d] flex items-center gap-2">
              <Calculator className="w-4 h-4" />
              {lbl.calcTitle}
            </h3>

            {result.personal_investment_calculator?.sip_scenarios && (
              <div className="space-y-2">
                <div className="text-xs font-bold text-cyan-300">
                  Monthly SIP Scenarios ({formatINR(result.personal_investment_calculator.monthly_sip_inr)}/mo × {result.personal_investment_calculator.horizon_years}Y)
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5 text-xs">
                  {result.personal_investment_calculator.sip_scenarios.scenarios.map((sc: any) => (
                    <div key={sc.scenario} className="p-3 rounded-xl bg-black/40 border border-white/10">
                      <div className="font-bold text-white">{sc.scenario}</div>
                      <div className="text-slate-400 font-term">Assumed Rate: {sc.assumed_annual_return_pct}%</div>
                      <div className="text-[#00ff9d] font-term font-bold mt-1">Post-Tax: {formatINR(sc.estimated_post_tax_value_inr)}</div>
                      <div className="text-amber-300 font-term text-[11px]">Real Power: {formatINR(sc.inflation_adjusted_real_value_inr)}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {(result.personal_investment_calculator?.lump_sum_scenarios || []).length > 0 && (
              <div className="space-y-2">
                <div className="text-xs font-bold text-cyan-300">
                  Lump-Sum Scenarios ({formatINR(result.personal_investment_calculator.lump_sum_inr)} × {result.personal_investment_calculator.horizon_years}Y)
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5 text-xs">
                  {result.personal_investment_calculator.lump_sum_scenarios.map((ls: any) => (
                    <div key={ls.scenario} className="p-3 rounded-xl bg-black/40 border border-white/10">
                      <div className="font-bold text-white">{ls.scenario}</div>
                      <div className="text-slate-400 font-term">Assumed Rate: {ls.assumed_annual_return_pct}%</div>
                      <div className="text-[#00e5ff] font-term font-bold mt-1">Post-Tax: {formatINR(ls.estimated_post_tax_value_inr)}</div>
                      <div className="text-amber-300 font-term text-[11px]">Real Power: {formatINR(ls.inflation_adjusted_real_value_inr)}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="text-[11px] text-slate-400">
              {result.personal_investment_calculator?.disclaimer}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
