"use client";

import React, { useEffect, useState } from "react";
import { TrendingUp, Coins, Repeat, Briefcase, Gamepad2, FileText, Trash2, Download, Printer, Search, RefreshCw, Scale } from "lucide-react";
import { apiRequest, formatINR } from "@/lib/api";
import { LanguageCode, TRANSLATIONS } from "@/lib/i18n";
import { AllocationDonutChart, SipGrowthBarChart } from "./Charts";
import { BeginnerTenQuestionsPanel, EvidencePairCards, ProvenanceBox } from "./ResearchReportPanel";

function DataStatusBadge({ status, language }: { status: string; language: LanguageCode }) {
  const t = TRANSLATIONS[language];
  if (status === "LIVE") {
    return <span className="px-2 py-0.5 rounded bg-emerald-500/20 border border-emerald-400/50 text-[#00ff9d] text-[10px] font-term">{t.liveBadge}</span>;
  }
  if (status === "DEMO_EDUCATIONAL") {
    return <span className="px-2 py-0.5 rounded bg-amber-500/20 border border-amber-400/50 text-amber-200 text-[10px] font-term">{t.demoBadge}</span>;
  }
  return <span className="px-2 py-0.5 rounded bg-rose-500/20 border border-rose-400/50 text-rose-200 text-[10px] font-term">{t.unavailableBadge}</span>;
}

export function StocksSection({ language }: { language: LanguageCode }) {
  const t = TRANSLATIONS[language];
  const [symbol, setSymbol] = useState("TCS.NS");
  const [companyQuery, setCompanyQuery] = useState("");
  const [directory, setDirectory] = useState<any[]>([]);
  const [totalListed, setTotalListed] = useState<number>(0);
  const [researchData, setResearchData] = useState<any>(null);
  const [researchLoading, setResearchLoading] = useState(false);

  const searchDirectory = async (q = companyQuery) => {
    try {
      const res = await apiRequest<any>(`/api/research/companies/search?q=${encodeURIComponent(q)}&limit=12`);
      setDirectory(res.items || []);
      setTotalListed(res.total_in_directory || 0);
    } catch {
      // ignore if offline
    }
  };

  const syncDirectory = async () => {
    await apiRequest("/api/research/companies/sync?force=true", { method: "POST" }).catch(() => {});
    searchDirectory(companyQuery);
  };

  const runDeepCompanyResearch = async (sym = symbol) => {
    setResearchLoading(true);
    try {
      const res = await apiRequest<any>(`/api/research/company/${encodeURIComponent(sym)}?lang=${language}`);
      setResearchData(res);
    } finally {
      setResearchLoading(false);
    }
  };

  useEffect(() => {
    searchDirectory("");
  }, []);

  const ca = researchData?.company_analysis;
  const f = ca?.fundamentals || {};
  const gov = ca?.governance_and_shareholding || {};
  const val = ca?.valuation_analysis || {};

  return (
    <div className="space-y-5">
      {/* Module 1: Complete NSE/BSE Listed Company Discovery */}
      <div className="glass-panel rounded-2xl p-5 space-y-4">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <h2 className="text-lg font-bold text-white flex items-center gap-2">
            <TrendingUp className="w-5 h-5 text-[#00ff9d]" />
            {t.nav.stocks} — Verified Company & Stock Selection Engine
          </h2>
          <button
            type="button"
            onClick={syncDirectory}
            className="px-3 py-1.5 rounded-lg bg-cyan-500/15 border border-cyan-400/40 text-cyan-200 text-xs flex items-center gap-1.5 cursor-pointer"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            Sync NSE Master ({totalListed})
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          <div className="flex gap-2">
            <input
              value={companyQuery}
              onChange={(e) => setCompanyQuery(e.target.value)}
              placeholder="Search NSE companies (name, symbol, ISIN)..."
              className="flex-1 rounded-xl bg-black/50 border border-white/15 px-3.5 py-2 text-xs text-white"
            />
            <button
              type="button"
              onClick={() => searchDirectory(companyQuery)}
              className="px-4 py-2 rounded-xl bg-cyan-400 text-[#040812] font-bold text-xs flex items-center gap-1 cursor-pointer"
            >
              <Search className="w-3.5 h-3.5" /> Directory
            </button>
          </div>

          <div className="flex gap-2">
            <input
              value={symbol}
              onChange={(e) => setSymbol(e.target.value)}
              placeholder="Analyze Symbol e.g. TCS.NS, INFY.NS, HDFCBANK.NS"
              className="flex-1 rounded-xl bg-black/50 border border-white/15 px-3.5 py-2 text-xs text-white font-term"
            />
            <button
              type="button"
              disabled={researchLoading}
              onClick={() => runDeepCompanyResearch()}
              className="px-4 py-2 rounded-xl bg-[#00ff9d] text-[#040812] font-bold text-xs cursor-pointer"
            >
              {researchLoading ? "Researching..." : "Deep Research"}
            </button>
          </div>
        </div>

        {directory.length > 0 && (
          <div className="flex flex-wrap gap-2">
            {directory.map((c) => (
              <button
                key={c.symbol}
                type="button"
                onClick={() => {
                  setSymbol(c.symbol);
                  runDeepCompanyResearch(c.symbol);
                }}
                className="text-[11px] px-2.5 py-1 rounded-lg bg-black/40 border border-white/10 hover:border-[#00ff9d]/50 text-slate-200 font-term cursor-pointer"
              >
                {c.base_symbol} • {c.company_name.slice(0, 26)}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Module 1 & 2 Deep Verified Analysis Result */}
      {ca && (
        <div className="space-y-5">
          <div className="glass-panel rounded-2xl p-5 space-y-4">
            <div className="flex items-center justify-between flex-wrap gap-2">
              <div>
                <div className="text-xs font-term text-cyan-300">{ca.symbol} • {ca.exchange} • ISIN: {ca.isin}</div>
                <h3 className="text-lg font-bold text-white">{ca.company_name}</h3>
              </div>
              <span className="px-3 py-1 rounded-lg bg-[#00ff9d]/15 border border-[#00ff9d]/40 text-[#00ff9d] text-xs font-bold">
                {ca.classification}
              </span>
            </div>

            {ca.verification_status === "DATA_UNAVAILABLE" ? (
              <div className="p-4 rounded-xl bg-rose-500/15 border border-rose-400/40 text-xs text-rose-200">
                {ca.error || "DATA UNAVAILABLE — Verified live company data could not be retrieved."}
              </div>
            ) : (
              <>
                <p className="text-xs text-slate-300 leading-relaxed">{ca.business_model_summary}</p>
                <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-3 text-xs">
                  <div className="p-3 rounded-xl bg-black/40 border border-white/10">Price: <strong className="block text-[#00ff9d] font-term">{formatINR(ca.current_price_inr)}</strong></div>
                  <div className="p-3 rounded-xl bg-black/40 border border-white/10">P/E / P/B: <strong className="block font-term">{f.pe_ratio ?? "N/A"}x / {f.pb_ratio ?? "N/A"}x</strong></div>
                  <div className="p-3 rounded-xl bg-black/40 border border-white/10">ROE / ROCE: <strong className="block font-term text-cyan-300">{f.roe_pct ?? "N/A"}% / {f.roce_pct ?? "N/A"}%</strong></div>
                  <div className="p-3 rounded-xl bg-black/40 border border-white/10">Debt/Equity: <strong className="block font-term">{f.debt_to_equity ?? "N/A"}</strong></div>
                  <div className="p-3 rounded-xl bg-black/40 border border-white/10">Op. Margin: <strong className="block font-term">{f.operating_margin_pct ?? "N/A"}%</strong></div>
                  <div className="p-3 rounded-xl bg-black/40 border border-white/10">Intrinsic Est.: <strong className="block font-term text-amber-300">{formatINR(val.intrinsic_value_estimate_inr)}</strong></div>
                </div>

                {/* Multi-year financial history table */}
                {(f.yearly_financial_history || []).length > 0 && (
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-[11px] font-term border-collapse">
                      <thead>
                        <tr className="border-b border-white/10 text-cyan-300">
                          <th className="py-1.5 pr-3">Period</th>
                          <th className="py-1.5 pr-3">Revenue (₹)</th>
                          <th className="py-1.5 pr-3">Net Profit (₹)</th>
                          <th className="py-1.5 pr-3">Op. Margin</th>
                          <th className="py-1.5 pr-3">Op. Cash Flow</th>
                          <th className="py-1.5">ROCE</th>
                        </tr>
                      </thead>
                      <tbody>
                        {f.yearly_financial_history.map((yr: any) => (
                          <tr key={yr.fiscal_period_end} className="border-b border-white/5 text-slate-300">
                            <td className="py-1.5 pr-3">{yr.fiscal_period_end}</td>
                            <td className="py-1.5 pr-3">{yr.revenue_inr ? formatINR(yr.revenue_inr) : "DATA UNAVAILABLE"}</td>
                            <td className="py-1.5 pr-3">{yr.net_profit_inr ? formatINR(yr.net_profit_inr) : "DATA UNAVAILABLE"}</td>
                            <td className="py-1.5 pr-3">{yr.operating_margin_pct !== null ? `${yr.operating_margin_pct}%` : "N/A"}</td>
                            <td className="py-1.5 pr-3">{yr.operating_cashflow_inr ? formatINR(yr.operating_cashflow_inr) : "DATA UNAVAILABLE"}</td>
                            <td className="py-1.5">{yr.roce_pct !== null ? `${yr.roce_pct}%` : "N/A"}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}

                {/* Governance & Downside */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
                  <div className="p-3.5 rounded-xl bg-black/35 border border-white/10 space-y-1">
                    <div className="font-bold text-cyan-300">Governance & Shareholding</div>
                    <div>Promoter/Insider Holding: <strong className="font-term">{gov.promoter_or_insider_holding_pct ?? "DATA UNAVAILABLE"}%</strong></div>
                    <div>Institutional Holding: <strong className="font-term">{gov.institutional_holding_pct ?? "DATA UNAVAILABLE"}%</strong></div>
                    <div className="text-amber-300/90">Pledging: {gov.promoter_pledging_pct}</div>
                    <div className="text-amber-300/90">Auditor Notes: {gov.auditor_qualifications_and_changes}</div>
                  </div>
                  <div className="p-3.5 rounded-xl bg-black/35 border border-white/10 space-y-1">
                    <div className="font-bold text-amber-300">Downside Scenarios & Assumptions</div>
                    {(val.downside_scenarios || []).map((ds: any) => (
                      <div key={ds.scenario}>
                        {ds.scenario}: <strong className="text-rose-300 font-term">{formatINR(ds.stressed_price_inr)} ({ds.implied_downside_pct}%)</strong>
                      </div>
                    ))}
                    <div className="text-[11px] text-slate-400 pt-1">{(val.assumptions || [])[0]}</div>
                  </div>
                </div>

                <EvidencePairCards supporting={ca.supporting_evidence} opposing={ca.opposing_evidence} />
              </>
            )}

            <ProvenanceBox provenance={ca.provenance} />
          </div>

          <BeginnerTenQuestionsPanel report={researchData?.beginner_report} language={language} />
        </div>
      )}
    </div>
  );
}

export function MutualFundsSection({ language }: { language: LanguageCode }) {
  const t = TRANSLATIONS[language];
  const [query, setQuery] = useState("");
  const [result, setResult] = useState<any>(null);
  const [selectedFund, setSelectedFund] = useState<any>(null);
  const [compareCodes, setCompareCodes] = useState("120716, 122639");
  const [compareResult, setCompareResult] = useState<any>(null);
  const [loadingFund, setLoadingFund] = useState(false);

  const search = async (q = query) => {
    const res = await apiRequest<any>(`/api/market/mutual-funds?q=${encodeURIComponent(q)}&allow_demo_fallback=false`);
    setResult(res);
  };

  const inspectFund = async (code: string) => {
    setLoadingFund(true);
    try {
      const res = await apiRequest<any>(`/api/research/mutual-fund/${encodeURIComponent(code)}?lang=${language}`);
      setSelectedFund(res);
    } finally {
      setLoadingFund(false);
    }
  };

  const runCompare = async () => {
    const codes = compareCodes.split(",").map((s) => s.trim()).filter(Boolean);
    if (codes.length < 2) return;
    const res = await apiRequest<any>("/api/research/mutual-funds/compare", {
      method: "POST",
      body: JSON.stringify({ scheme_codes: codes }),
    });
    setCompareResult(res);
  };

  useEffect(() => {
    search("");
  }, []);

  const mf = selectedFund?.mutual_fund_analysis;

  return (
    <div className="space-y-5">
      <div className="glass-panel rounded-2xl p-5 space-y-4">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <h2 className="text-lg font-bold text-white flex items-center gap-2">
            <Coins className="w-5 h-5 text-[#00ff9d]" />
            {t.nav.mutual_funds} (Official AMFI Registry + Risk-Adjusted Research)
          </h2>
          {result && <DataStatusBadge status={result.update_status} language={language} />}
        </div>

        <div className="flex flex-col sm:flex-row gap-2.5">
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search AMFI schemes (e.g., Nifty 50 Direct, Parag Parikh, Liquid)..."
            className="flex-1 rounded-xl bg-black/50 border border-white/15 px-3.5 py-2 text-sm text-white"
          />
          <button type="button" onClick={() => search()} className="px-5 py-2 rounded-xl bg-[#00ff9d] text-[#040812] font-bold text-sm cursor-pointer">
            Search AMFI
          </button>
        </div>

        {result?.error && <div className="text-xs text-rose-300">{result.error}</div>}

        <div className="space-y-2 max-h-72 overflow-y-auto">
          {(result?.items || []).map((f: any) => (
            <div key={f.scheme_code} className="p-3 rounded-xl bg-black/35 border border-white/10 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
              <div>
                <div className="text-xs font-bold text-white">{f.scheme_name}</div>
                <div className="text-[11px] text-slate-400 font-term">
                  Code: {f.scheme_code} • {f.plan_type || "—"} / {f.option_type || "—"} • {f.category}
                </div>
              </div>
              <div className="flex items-center gap-3 shrink-0">
                <div className="text-right font-term">
                  <div className="text-xs font-bold text-[#00ff9d]">NAV: {formatINR(f.nav_inr)}</div>
                  <div className="text-[10px] text-slate-400">{f.nav_date}</div>
                </div>
                <button
                  type="button"
                  onClick={() => inspectFund(f.scheme_code)}
                  className="px-3 py-1.5 rounded-lg bg-cyan-400 text-[#040812] font-bold text-[11px] cursor-pointer"
                >
                  Analyze
                </button>
              </div>
            </div>
          ))}
        </div>

        {/* Fair Peer Comparison */}
        <div className="pt-2 border-t border-white/10 flex flex-wrap gap-2 items-center">
          <Scale className="w-4 h-4 text-cyan-300" />
          <input
            value={compareCodes}
            onChange={(e) => setCompareCodes(e.target.value)}
            placeholder="Compare AMFI Scheme Codes (comma separated)"
            className="flex-1 min-w-[220px] rounded-xl bg-black/50 border border-white/15 px-3 py-1.5 text-xs text-white font-term"
          />
          <button type="button" onClick={runCompare} className="px-4 py-1.5 rounded-xl bg-cyan-400 text-[#040812] font-bold text-xs cursor-pointer">
            Fair Peer Comparison
          </button>
        </div>

        {compareResult && (
          <div className="p-3.5 rounded-xl bg-black/45 border border-cyan-500/30 space-y-2 text-xs">
            <div className="text-cyan-300 font-bold">{compareResult.methodology}</div>
            {compareResult.same_category_warning && <div className="text-amber-300">{compareResult.same_category_warning}</div>}
            {(compareResult.compared || []).map((c: any) => (
              <div key={c.scheme_code} className="flex flex-wrap justify-between border-b border-white/5 pb-1 font-term">
                <span className="text-white">{c.scheme_name} ({c.plan_type})</span>
                <span className="text-[#00ff9d]">3Y: {c.cagr_3y_pct ?? "N/A"}% | Sharpe: {c.sharpe_ratio ?? "N/A"} | MaxDD: {c.max_drawdown_pct ?? "N/A"}%</span>
              </div>
            ))}
          </div>
        )}
      </div>

      {loadingFund && <div className="text-xs font-term text-[#00ff9d]">Analyzing AMFI historical NAV series...</div>}

      {mf && (
        <div className="space-y-5">
          <div className="glass-panel rounded-2xl p-5 space-y-4">
            <div className="flex items-center justify-between flex-wrap gap-2">
              <div>
                <div className="text-xs font-term text-cyan-300">AMFI #{mf.scheme_code} • {mf.amc} • {mf.plan_type} / {mf.option_type}</div>
                <h3 className="text-base font-bold text-white">{mf.scheme_name}</h3>
              </div>
              <span className="px-2.5 py-1 rounded bg-white/10 text-amber-200 text-xs font-term">
                Riskometer: {mf.risk_metrics?.riskometer || "DATA UNAVAILABLE"}
              </span>
            </div>

            {mf.verification_status === "DATA_UNAVAILABLE" ? (
              <div className="text-xs text-rose-300">{mf.error}</div>
            ) : (
              <>
                <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-3 text-xs">
                  <div className="p-3 rounded-xl bg-black/40 border border-white/10">1Y / 3Y CAGR: <strong className="block text-[#00ff9d] font-term">{mf.returns?.cagr_1y_pct ?? "N/A"}% / {mf.returns?.cagr_3y_pct ?? "N/A"}%</strong></div>
                  <div className="p-3 rounded-xl bg-black/40 border border-white/10">5Y / 10Y CAGR: <strong className="block text-[#00ff9d] font-term">{mf.returns?.cagr_5y_pct ?? "N/A"}% / {mf.returns?.cagr_10y_pct ?? "N/A"}%</strong></div>
                  <div className="p-3 rounded-xl bg-black/40 border border-white/10">Std Dev: <strong className="block font-term">{mf.risk_metrics?.std_dev_pct ?? "N/A"}%</strong></div>
                  <div className="p-3 rounded-xl bg-black/40 border border-white/10">Sharpe Ratio: <strong className="block text-cyan-300 font-term">{mf.risk_metrics?.sharpe_ratio ?? "N/A"}</strong></div>
                  <div className="p-3 rounded-xl bg-black/40 border border-white/10">Max Drawdown: <strong className="block text-rose-300 font-term">{mf.risk_metrics?.max_drawdown_pct ?? "N/A"}%</strong></div>
                  <div className="p-3 rounded-xl bg-black/40 border border-white/10">3Y Rolling Avg: <strong className="block font-term">{mf.returns?.rolling_3y?.mean_cagr_pct ?? "N/A"}%</strong></div>
                </div>
                <div className="p-3 rounded-xl bg-black/30 border border-white/10 text-[11px] text-amber-200/90">
                  Factsheet Disclosures (Expense Ratio, Exit Load, Stock Holdings, Fund Manager): DATA UNAVAILABLE in AMFI daily feed — verify on official AMC monthly factsheet.
                </div>
                <EvidencePairCards supporting={mf.supporting_evidence} opposing={mf.opposing_evidence} />
                <ProvenanceBox provenance={mf.provenance} />
              </>
            )}
          </div>
          <BeginnerTenQuestionsPanel report={selectedFund?.beginner_report} language={language} />
        </div>
      )}
    </div>
  );
}

export function SipManagerSection({ language, onChanged }: { language: LanguageCode; onChanged: () => void }) {
  const t = TRANSLATIONS[language];
  const [monthly, setMonthly] = useState(5000);
  const [rate, setRate] = useState(12);
  const [years, setYears] = useState(10);
  const [stepUp, setStepUp] = useState(0);
  const [calcRes, setCalcRes] = useState<any>(null);

  const [sips, setSips] = useState<any[]>([]);
  const [fundName, setFundName] = useState("Nifty 50 Index Direct Fund");
  const [scenariosRes, setScenariosRes] = useState<any>(null);

  const runCalc = async () => {
    const [res, scen] = await Promise.all([
      apiRequest<any>("/api/calc/sip", {
        method: "POST",
        body: JSON.stringify({
          monthly_investment_inr: Number(monthly),
          annual_return_pct: Number(rate),
          years: Number(years),
          step_up_pct_yearly: Number(stepUp),
        }),
      }),
      apiRequest<any>("/api/calc/sip-scenarios", {
        method: "POST",
        body: JSON.stringify({
          monthly_investment_inr: Number(monthly),
          years: Number(years),
          base_return_pct: Number(rate),
        }),
      }),
    ]);
    setCalcRes(res);
    setScenariosRes(scen);
  };

  const loadSips = () => {
    apiRequest<any>("/api/sips").then((d) => setSips(d.sips || [])).catch(() => {});
  };

  useEffect(() => {
    runCalc();
    loadSips();
  }, []);

  const addSip = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/api/sips", {
      method: "POST",
      body: JSON.stringify({
        fund_name: fundName,
        monthly_amount_inr: Number(monthly),
        step_up_pct_yearly: Number(stepUp),
        expected_annual_return_pct: Number(rate),
        duration_years: Number(years),
      }),
    });
    loadSips();
    onChanged();
  };

  const removeSip = async (id: string) => {
    await apiRequest(`/api/sips/${id}`, { method: "DELETE" });
    loadSips();
    onChanged();
  };

  return (
    <div className="space-y-5">
      <div className="glass-panel rounded-2xl p-5 space-y-4">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <h2 className="text-lg font-bold text-white flex items-center gap-2">
            <Repeat className="w-5 h-5 text-[#00ff9d]" />
            {t.nav.sip_manager}
          </h2>
          <span className="text-[11px] font-term text-amber-300">{t.estimateLabel}</span>
        </div>

        <form onSubmit={addSip} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 items-end">
          <div className="lg:col-span-2">
            <label className="block text-xs text-slate-300 mb-1">Fund / Plan Name</label>
            <input value={fundName} onChange={(e) => setFundName(e.target.value)} className="w-full rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-sm text-white" />
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1">Monthly SIP (₹)</label>
            <input type="number" min="100" value={monthly} onChange={(e) => setMonthly(Number(e.target.value))} className="w-full rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-sm text-white" />
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1">Est. Return (% p.a.)</label>
            <input type="number" step="0.5" value={rate} onChange={(e) => setRate(Number(e.target.value))} className="w-full rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-sm text-white" />
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1">Years / Step-Up %</label>
            <div className="flex gap-2">
              <input type="number" min="1" max="50" value={years} onChange={(e) => setYears(Number(e.target.value))} className="w-1/2 rounded-xl bg-black/50 border border-white/15 px-2.5 py-2 text-sm text-white" />
              <input type="number" min="0" max="50" value={stepUp} onChange={(e) => setStepUp(Number(e.target.value))} title="Yearly Step-Up %" className="w-1/2 rounded-xl bg-black/50 border border-white/15 px-2.5 py-2 text-sm text-white" />
            </div>
          </div>
          <div className="sm:col-span-2 lg:col-span-5 flex flex-wrap gap-3">
            <button type="button" onClick={runCalc} className="px-4 py-2 rounded-xl bg-cyan-400 text-[#040812] font-bold text-xs cursor-pointer">
              {t.calculateBtn}
            </button>
            <button type="submit" className="px-4 py-2 rounded-xl bg-[#00ff9d] text-[#040812] font-bold text-xs cursor-pointer">
              + Save SIP Plan
            </button>
          </div>
        </form>

        {calcRes && (
          <div className="space-y-4 pt-2">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div className="p-3.5 rounded-xl bg-black/40 border border-white/10">
                <div className="text-xs text-slate-400">Total Invested</div>
                <div className="text-lg font-bold text-cyan-300 font-term">{formatINR(calcRes.total_invested_inr)}</div>
              </div>
              <div className="p-3.5 rounded-xl bg-black/40 border border-[#00ff9d]/30">
                <div className="text-xs text-slate-400">Projected Value (Estimate)</div>
                <div className="text-lg font-bold text-[#00ff9d] font-term">{formatINR(calcRes.projected_future_value_inr)}</div>
              </div>
              <div className="p-3.5 rounded-xl bg-black/40 border border-white/10">
                <div className="text-xs text-slate-400">Today&apos;s Purchasing Power (6% Inf.)</div>
                <div className="text-lg font-bold text-amber-300 font-term">{formatINR(calcRes.inflation_adjusted_value_inr)}</div>
              </div>
            </div>
            <SipGrowthBarChart schedule={calcRes.yearly_schedule || []} />
            {scenariosRes && (
              <div className="p-4 rounded-xl bg-black/40 border border-cyan-500/25 space-y-2">
                <div className="text-xs font-bold text-cyan-300">Market Stress Scenarios & Possible Losses (Post-Tax Estimate)</div>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5 text-xs">
                  {scenariosRes.scenarios.map((sc: any) => (
                    <div key={sc.scenario} className="p-3 rounded-lg bg-white/5 border border-white/10">
                      <div className="font-bold text-white">{sc.scenario}</div>
                      <div className="text-slate-400 font-term">Rate: {sc.assumed_annual_return_pct}%</div>
                      <div className="text-[#00ff9d] font-term font-bold mt-1">Post-Tax: {formatINR(sc.estimated_post_tax_value_inr)}</div>
                      <div className="text-amber-300 font-term text-[11px]">Real Power: {formatINR(sc.inflation_adjusted_real_value_inr)}</div>
                    </div>
                  ))}
                </div>
                <div className="text-[11px] text-rose-300">{scenariosRes.possible_loss_awareness?.explanation}</div>
              </div>
            )}
          </div>
        )}
      </div>

      <div className="glass-panel rounded-2xl p-5 space-y-3">
        <h3 className="text-sm font-bold text-white">Your Active SIP Plans</h3>
        {sips.length === 0 ? (
          <p className="text-xs text-slate-400">No SIP plans saved yet.</p>
        ) : (
          <div className="space-y-2">
            {sips.map((s) => (
              <div key={s.id} className="p-3 rounded-xl bg-black/35 border border-white/10 flex items-center justify-between gap-3">
                <div>
                  <div className="text-sm font-bold text-white">{s.fund_name}</div>
                  <div className="text-xs text-slate-400 font-term">
                    {formatINR(s.monthly_amount_inr)}/mo • {s.duration_years}Y • Est. {formatINR(s.projection?.projected_future_value_inr)}
                  </div>
                </div>
                <button type="button" onClick={() => removeSip(s.id)} className="p-2 text-rose-400 hover:bg-rose-500/15 rounded-lg cursor-pointer">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export function PortfolioSection({ language, onChanged }: { language: LanguageCode; onChanged: () => void }) {
  const t = TRANSLATIONS[language];
  const [data, setData] = useState<any>(null);
  const [category, setCategory] = useState("mutual_fund");
  const [symbol, setSymbol] = useState("NIFTY50");
  const [name, setName] = useState("UTI Nifty 50 Index Fund");
  const [qty, setQty] = useState(100);
  const [buyPrice, setBuyPrice] = useState(145);
  const [curPrice, setCurPrice] = useState(162);

  const load = () => apiRequest<any>("/api/portfolio").then(setData).catch(() => {});
  useEffect(() => {
    load();
  }, []);

  const addHolding = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/api/portfolio", {
      method: "POST",
      body: JSON.stringify({
        asset_category: category,
        symbol_or_code: symbol,
        name,
        quantity: Number(qty),
        avg_buy_price_inr: Number(buyPrice),
        current_price_inr: Number(curPrice),
      }),
    });
    load();
    onChanged();
  };

  const remove = async (id: string) => {
    await apiRequest(`/api/portfolio/${id}`, { method: "DELETE" });
    load();
    onChanged();
  };

  return (
    <div className="space-y-5">
      <div className="glass-panel rounded-2xl p-5 space-y-4">
        <h2 className="text-lg font-bold text-white flex items-center gap-2">
          <Briefcase className="w-5 h-5 text-[#00ff9d]" />
          {t.nav.portfolio} (Stocks, MF, Gold, Silver, FD, Bonds, Cash)
        </h2>

        <form onSubmit={addHolding} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3 items-end">
          <div>
            <label className="block text-xs text-slate-300 mb-1">Category</label>
            <select value={category} onChange={(e) => setCategory(e.target.value)} className="w-full rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-xs text-white">
              <option value="stock">Stock</option>
              <option value="mutual_fund">Mutual Fund</option>
              <option value="gold">Gold</option>
              <option value="silver">Silver</option>
              <option value="fd">Fixed Deposit (FD)</option>
              <option value="bond">Bond</option>
              <option value="cash">Cash</option>
              <option value="other">Other</option>
            </select>
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1">Symbol/Code</label>
            <input required value={symbol} onChange={(e) => setSymbol(e.target.value)} className="w-full rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-xs text-white font-term" />
          </div>
          <div className="lg:col-span-2">
            <label className="block text-xs text-slate-300 mb-1">Asset Name</label>
            <input required value={name} onChange={(e) => setName(e.target.value)} className="w-full rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-xs text-white" />
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1">Qty & Buy ₹</label>
            <div className="flex gap-1.5">
              <input type="number" step="any" min="0.0001" value={qty} onChange={(e) => setQty(Number(e.target.value))} className="w-1/2 rounded-xl bg-black/50 border border-white/15 px-2 py-2 text-xs text-white" />
              <input type="number" step="any" min="0" value={buyPrice} onChange={(e) => setBuyPrice(Number(e.target.value))} className="w-1/2 rounded-xl bg-black/50 border border-white/15 px-2 py-2 text-xs text-white" />
            </div>
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1">Current ₹</label>
            <div className="flex gap-1.5">
              <input type="number" step="any" min="0" value={curPrice} onChange={(e) => setCurPrice(Number(e.target.value))} className="w-full rounded-xl bg-black/50 border border-white/15 px-2 py-2 text-xs text-white" />
              <button type="submit" className="px-3 py-2 rounded-xl bg-[#00ff9d] text-[#040812] font-bold text-xs cursor-pointer shrink-0">
                +{t.addBtn}
              </button>
            </div>
          </div>
        </form>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="glass-panel rounded-2xl p-5">
          <h3 className="text-sm font-bold text-[#00ff9d] mb-3">Recorded Allocation</h3>
          <AllocationDonutChart items={data?.allocation?.allocation || []} />
        </div>
        <div className="glass-panel rounded-2xl p-5 space-y-2.5">
          <h3 className="text-sm font-bold text-white">Holdings Ledger</h3>
          {(data?.holdings || []).map((h: any) => (
            <div key={h.id} className="p-3 rounded-xl bg-black/35 border border-white/10 flex items-center justify-between gap-2 text-xs">
              <div>
                <div className="font-bold text-white">{h.name} <span className="text-cyan-300 font-term">({h.asset_category})</span></div>
                <div className="text-slate-400 font-term">Qty {h.quantity} @ {formatINR(h.avg_buy_price_inr)} → Now {formatINR(h.current_price_inr)}</div>
              </div>
              <div className="flex items-center gap-3">
                <div className={`font-term font-bold ${h.pnl.is_profit ? "text-[#00ff9d]" : "text-rose-400"}`}>
                  {formatINR(h.pnl.profit_loss_inr)} ({h.pnl.profit_loss_pct}%)
                </div>
                <button type="button" onClick={() => remove(h.id)} className="text-rose-400 hover:text-rose-300 cursor-pointer">
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function PaperTradingSection({ language }: { language: LanguageCode }) {
  const t = TRANSLATIONS[language];
  const [state, setState] = useState<any>(null);
  const [symbol, setSymbol] = useState("TCS.NS");
  const [side, setSide] = useState<"BUY" | "SELL">("BUY");
  const [qty, setQty] = useState(5);
  const [err, setErr] = useState("");

  const load = () => apiRequest<any>("/api/paper-trade").then(setState).catch(() => {});
  useEffect(() => {
    load();
  }, []);

  const trade = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    try {
      const res = await apiRequest<any>("/api/paper-trade", {
        method: "POST",
        body: JSON.stringify({ symbol, side, quantity: Number(qty) }),
      });
      setState(res);
    } catch (e: any) {
      setErr(e.message);
    }
  };

  return (
    <div className="glass-panel rounded-2xl p-5 space-y-4">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <h2 className="text-lg font-bold text-white flex items-center gap-2">
          <Gamepad2 className="w-5 h-5 text-[#00ff9d]" />
          {t.nav.paper_trading}
        </h2>
        <span className="px-2.5 py-1 rounded bg-cyan-500/15 border border-cyan-400/40 text-cyan-200 text-[11px] font-term">
          100% VIRTUAL PRACTICE • ZERO REAL MONEY
        </span>
      </div>

      {state && (
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
          <div className="p-3.5 rounded-xl bg-black/40 border border-white/10">
            Virtual Cash: <strong className="text-[#00ff9d] font-term block text-base mt-0.5">{formatINR(state.virtual_cash_inr)}</strong>
          </div>
          <div className="p-3.5 rounded-xl bg-black/40 border border-white/10">
            Virtual Holdings: <strong className="text-cyan-300 font-term block text-base mt-0.5">{formatINR(state.holdings_value_inr)}</strong>
          </div>
          <div className="p-3.5 rounded-xl bg-black/40 border border-[#00ff9d]/30">
            Total Virtual Equity: <strong className="text-white font-term block text-base mt-0.5">{formatINR(state.total_virtual_equity_inr)}</strong>
          </div>
        </div>
      )}

      {err && <div className="text-xs text-rose-300 bg-rose-500/15 p-2.5 rounded-lg">{err}</div>}

      <form onSubmit={trade} className="flex flex-wrap gap-3 items-end">
        <div>
          <label className="block text-xs text-slate-300 mb-1">Reference Stock</label>
          <select value={symbol} onChange={(e) => setSymbol(e.target.value)} className="rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-xs text-white font-term">
            <option value="TCS.NS">TCS.NS (₹3,950 Demo)</option>
            <option value="HDFCBANK.NS">HDFCBANK.NS (₹1,720 Demo)</option>
            <option value="RELIANCE.NS">RELIANCE.NS (₹1,285 Demo)</option>
            <option value="INFY.NS">INFY.NS (₹1,860 Demo)</option>
            <option value="ITC.NS">ITC.NS (₹468 Demo)</option>
            <option value="GOLDBEES.NS">GOLDBEES.NS (₹64.50 Demo)</option>
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-300 mb-1">Action</label>
          <select value={side} onChange={(e) => setSide(e.target.value as "BUY" | "SELL")} className="rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-xs text-white">
            <option value="BUY">VIRTUAL BUY</option>
            <option value="SELL">VIRTUAL SELL</option>
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-300 mb-1">Quantity</label>
          <input type="number" min="1" value={qty} onChange={(e) => setQty(Number(e.target.value))} className="w-24 rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-xs text-white" />
        </div>
        <button type="submit" className="px-5 py-2 rounded-xl bg-[#00ff9d] text-[#040812] font-bold text-xs cursor-pointer">
          Execute Paper Order
        </button>
      </form>

      {(state?.positions || []).length > 0 && (
        <div className="space-y-2 pt-2">
          <div className="text-xs font-bold text-slate-300">Open Virtual Positions</div>
          {state.positions.map((p: any) => (
            <div key={p.symbol} className="p-3 rounded-xl bg-black/35 border border-white/10 flex justify-between text-xs font-term">
              <span>{p.symbol} × {p.quantity}</span>
              <span className={p.pnl_inr >= 0 ? "text-[#00ff9d]" : "text-rose-400"}>
                Value: {formatINR(p.current_value_inr)} (P&L {formatINR(p.pnl_inr)})
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export function ReportsSection({ language, wealthSummary }: { language: LanguageCode; wealthSummary: any }) {
  const t = TRANSLATIONS[language];
  const [gainInr, setGainInr] = useState(150000);
  const [months, setMonths] = useState(14);
  const [assetType, setAssetType] = useState("equity");
  const [taxRes, setTaxRes] = useState<any>(null);

  const calcTax = async () => {
    const res = await apiRequest<any>("/api/calc/tax", {
      method: "POST",
      body: JSON.stringify({ asset_type: assetType, gain_inr: Number(gainInr), holding_months: Number(months), income_slab_pct: 20 }),
    });
    setTaxRes(res);
  };

  useEffect(() => {
    calcTax();
  }, []);

  const exportJson = async () => {
    const data = await apiRequest<any>("/api/profile/export");
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `my-wealth-ai-export-${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-5">
      <div className="glass-panel rounded-2xl p-5 space-y-4">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <h2 className="text-lg font-bold text-white flex items-center gap-2">
            <FileText className="w-5 h-5 text-[#00ff9d]" />
            {t.nav.reports}
          </h2>
          <div className="flex gap-2">
            <button type="button" onClick={exportJson} className="px-3.5 py-2 rounded-xl bg-[#00ff9d] text-[#040812] font-bold text-xs flex items-center gap-1.5 cursor-pointer">
              <Download className="w-3.5 h-3.5" />
              {t.exportDataBtn}
            </button>
            <button type="button" onClick={() => window.print()} className="px-3.5 py-2 rounded-xl border border-cyan-400/40 text-cyan-200 text-xs flex items-center gap-1.5 cursor-pointer">
              <Printer className="w-3.5 h-3.5" />
              Print
            </button>
          </div>
        </div>

        <div className="p-4 rounded-xl bg-black/40 border border-white/10 text-xs space-y-1.5 font-term">
          <div>OWNER: {wealthSummary?.owner_name}</div>
          <div>NET WORTH (ACTUAL RECORDED): {formatINR(wealthSummary?.actual_recorded?.net_worth_inr)}</div>
          <div>PORTFOLIO VALUE: {formatINR(wealthSummary?.actual_recorded?.portfolio_value_inr)}</div>
          <div>ACTIVE MONTHLY SIP: {formatINR(wealthSummary?.actual_recorded?.active_monthly_sip_inr)}</div>
        </div>
      </div>

      <div className="glass-panel rounded-2xl p-5 space-y-4">
        <h3 className="text-sm font-bold text-cyan-300">Indian Capital Gains Tax Estimator (Educational)</h3>
        <div className="flex flex-wrap gap-3 items-end">
          <div>
            <label className="block text-xs text-slate-300 mb-1">Asset Type</label>
            <select value={assetType} onChange={(e) => setAssetType(e.target.value)} className="rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-xs text-white">
              <option value="equity">Equity / Equity Mutual Fund</option>
              <option value="gold">Gold / Silver</option>
              <option value="fd">Fixed Deposit / Debt Interest</option>
            </select>
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1">Profit / Gain (₹)</label>
            <input type="number" value={gainInr} onChange={(e) => setGainInr(Number(e.target.value))} className="rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-xs text-white" />
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1">Holding Months</label>
            <input type="number" min="0" value={months} onChange={(e) => setMonths(Number(e.target.value))} className="w-28 rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-xs text-white" />
          </div>
          <button type="button" onClick={calcTax} className="px-4 py-2 rounded-xl bg-cyan-400 text-[#040812] font-bold text-xs cursor-pointer">
            {t.calculateBtn}
          </button>
        </div>

        {taxRes && (
          <div className="p-3.5 rounded-xl bg-black/40 border border-cyan-500/25 text-xs space-y-1">
            <div>Category: <strong className="text-cyan-300 font-term">{taxRes.tax_category}</strong></div>
            <div>Estimated Tax + 4% Cess: <strong className="text-amber-300 font-term">{formatINR(taxRes.total_estimated_tax_inr)}</strong></div>
            <div>Net Post-Tax Gain: <strong className="text-[#00ff9d] font-term">{formatINR(taxRes.net_post_tax_gain_inr)}</strong></div>
            <div className="text-[11px] text-slate-400">{taxRes.disclaimer}</div>
          </div>
        )}
      </div>
    </div>
  );
}
