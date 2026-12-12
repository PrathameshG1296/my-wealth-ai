"use client";

import React, { useEffect, useState } from "react";
import {
  Bot,
  ShieldCheck,
  Compass,
  Globe2,
  AlertOctagon,
  Cpu,
  Mic,
  Volume2,
  CheckCircle2,
  XCircle,
  AlertTriangle,
} from "lucide-react";
import { apiRequest, formatINR } from "@/lib/api";
import { LanguageCode, TRANSLATIONS } from "@/lib/i18n";
import { isVoiceRecognitionSupported, speakText, startVoiceInput } from "@/lib/voice";
import { BeginnerTenQuestionsPanel, EvidencePairCards } from "./ResearchReportPanel";

export function AiResearchSection({
  language,
  initialQuestion,
}: {
  language: LanguageCode;
  initialQuestion?: string;
}) {
  const t = TRANSLATIONS[language];
  const [question, setQuestion] = useState(initialQuestion || "");
  const [symbol, setSymbol] = useState("");
  const [loading, setLoading] = useState(false);
  const [answer, setAnswer] = useState<any>(null);

  const ask = async (qOverride?: string) => {
    const qText = (qOverride ?? question).trim();
    if (!qText) return;
    setLoading(true);
    try {
      const res = await apiRequest<any>("/api/ai/ask", {
        method: "POST",
        body: JSON.stringify({ question: qText, language, symbol: symbol.trim() || null, allow_demo_data: true }),
      });
      setAnswer(res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (initialQuestion) {
      setQuestion(initialQuestion);
      ask(initialQuestion);
    }
  }, [initialQuestion]);

  return (
    <div className="glass-panel rounded-2xl p-5 space-y-4">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <h2 className="text-lg font-bold text-white flex items-center gap-2">
          <Bot className="w-5 h-5 text-[#00ff9d]" />
          {t.nav.ai_research}
        </h2>
        {isVoiceRecognitionSupported() && (
          <button
            type="button"
            onClick={() => startVoiceInput(language, (txt) => setQuestion(txt), () => { })}
            className="px-3 py-1.5 rounded-lg bg-cyan-500/15 border border-cyan-400/40 text-cyan-200 text-xs flex items-center gap-1.5 cursor-pointer"
          >
            <Mic className="w-3.5 h-3.5" />
            {t.voiceAskBtn}
          </button>
        )}
      </div>

      <div className="flex flex-wrap gap-2">
        {t.quickPrompts.map((qp) => (
          <button
            key={qp}
            type="button"
            onClick={() => {
              setQuestion(qp);
              ask(qp);
            }}
            className="text-xs px-3 py-1.5 rounded-full bg-white/5 border border-white/10 text-slate-200 hover:border-[#00ff9d]/50 cursor-pointer"
          >
            {qp}
          </button>
        ))}
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          ask();
        }}
        className="grid grid-cols-1 sm:grid-cols-4 gap-2.5"
      >
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask any beginner finance question..."
          className="sm:col-span-2 rounded-xl bg-black/50 border border-white/15 px-3.5 py-2.5 text-sm text-white"
        />
        <input
          value={symbol}
          onChange={(e) => setSymbol(e.target.value)}
          placeholder="Optional symbol (TCS.NS)"
          className="rounded-xl bg-black/50 border border-white/15 px-3.5 py-2.5 text-sm text-white font-term"
        />
        <button disabled={loading} type="submit" className="rounded-xl bg-[#00ff9d] text-[#040812] font-bold text-sm py-2.5 cursor-pointer">
          {loading ? "..." : t.continueBtn}
        </button>
      </form>

      {answer && (
        <div className="p-4 rounded-xl bg-black/45 border border-[#00ff9d]/30 space-y-3">
          <div className="flex items-start justify-between gap-3">
            <p className="text-sm text-white leading-relaxed">{answer.direct_answer}</p>
            <button
              type="button"
              onClick={() => speakText(answer.direct_answer, language)}
              className="p-2 rounded-lg bg-cyan-500/15 text-cyan-200 shrink-0 cursor-pointer"
              title={t.speakBtn}
            >
              <Volume2 className="w-4 h-4" />
            </button>
          </div>
          {answer.decision && (
            <div className="text-xs border-t border-white/10 pt-2.5 space-y-1">
              <div className="font-term text-cyan-300">
                CENTRAL DECISION VERDICT: <strong className="text-[#00ff9d]">{answer.decision.verdict}</strong>
              </div>
              <div className="text-slate-300">{answer.decision.plain_language_summary}</div>
              <div className="text-[11px] text-slate-400">{answer.decision.disclaimer}</div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export function RiskProtectionSection({ language }: { language: LanguageCode }) {
  const t = TRANSLATIONS[language];
  const [returnsStr, setReturnsStr] = useState("1.5, -0.8, 2.2, 1.9, -2.5, 1.1, 0.9, 1.8");
  const [riskRes, setRiskRes] = useState<any>(null);

  const calc = async () => {
    const nums = returnsStr.split(",").map((s) => Number(s.trim())).filter((n) => !Number.isNaN(n));
    if (nums.length < 2) return;
    const res = await apiRequest<any>("/api/calc/risk", {
      method: "POST",
      body: JSON.stringify({ periodic_returns_pct: nums, periods_per_year: 12 }),
    });
    setRiskRes(res);
  };

  useEffect(() => {
    calc();
  }, []);

  return (
    <div className="glass-panel rounded-2xl p-5 space-y-4">
      <h2 className="text-lg font-bold text-white flex items-center gap-2">
        <ShieldCheck className="w-5 h-5 text-[#00ff9d]" />
        {t.nav.risk_protection}
      </h2>
      <p className="text-xs text-slate-300">
        Capital protection rules: keep 6 months emergency fund, avoid single-stock over-concentration, and measure volatility/drawdown deterministically.
      </p>

      <div className="flex flex-col sm:flex-row gap-2.5">
        <input
          value={returnsStr}
          onChange={(e) => setReturnsStr(e.target.value)}
          className="flex-1 rounded-xl bg-black/50 border border-white/15 px-3.5 py-2 text-xs text-white font-term"
        />
        <button type="button" onClick={calc} className="px-4 py-2 rounded-xl bg-cyan-400 text-[#040812] font-bold text-xs cursor-pointer">
          Compute Risk Metrics
        </button>
      </div>

      {riskRes && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
          <div className="p-3 rounded-xl bg-black/40 border border-white/10">Annualized Volatility: <strong className="block text-amber-300 font-term text-base">{riskRes.annualized_volatility_pct}%</strong></div>
          <div className="p-3 rounded-xl bg-black/40 border border-white/10">Sharpe Ratio: <strong className="block text-[#00ff9d] font-term text-base">{riskRes.sharpe_ratio}</strong></div>
          <div className="p-3 rounded-xl bg-black/40 border border-white/10">Max Drawdown: <strong className="block text-rose-400 font-term text-base">{riskRes.max_drawdown_pct}%</strong></div>
          <div className="p-3 rounded-xl bg-black/40 border border-white/10">Risk Band: <strong className="block text-cyan-300 font-term text-base">{riskRes.risk_level}</strong></div>
        </div>
      )}
    </div>
  );
}

export function FuturePlannerSection({ language, onChanged }: { language: LanguageCode; onChanged: () => void }) {
  const t = TRANSLATIONS[language];
  const [goals, setGoals] = useState<any[]>([]);
  const [title, setTitle] = useState("Child Education / Home");
  const [target, setTarget] = useState(1500000);
  const [years, setYears] = useState(10);

  const [retAge, setRetAge] = useState(60);
  const [curAge, setCurAge] = useState(30);
  const [expMonthly, setExpMonthly] = useState(35000);
  const [retRes, setRetRes] = useState<any>(null);
  const [backtestRes, setBacktestRes] = useState<any>(null);

  const loadGoals = () => apiRequest<any>("/api/goals").then((d) => setGoals(d.goals || [])).catch(() => { });

  const runRetirement = async () => {
    const res = await apiRequest<any>("/api/calc/retirement", {
      method: "POST",
      body: JSON.stringify({ current_age: curAge, retirement_age: retAge, life_expectancy_age: 85, monthly_expense_today_inr: expMonthly }),
    });
    setRetRes(res);
  };

  const runBacktest = async () => {
    const res = await apiRequest<any>("/api/calc/backtest", {
      method: "POST",
      body: JSON.stringify({ monthly_sip_inr: 5000 }),
    });
    setBacktestRes(res);
  };

  useEffect(() => {
    loadGoals();
    runRetirement();
    runBacktest();
  }, []);

  const addGoal = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiRequest("/api/goals", {
      method: "POST",
      body: JSON.stringify({ title, target_amount_inr: Number(target), target_years: Number(years) }),
    });
    loadGoals();
    onChanged();
  };

  return (
    <div className="space-y-5">
      {/* Goal Planner */}
      <div className="glass-panel rounded-2xl p-5 space-y-4">
        <h2 className="text-lg font-bold text-white flex items-center gap-2">
          <Compass className="w-5 h-5 text-[#00ff9d]" />
          {t.nav.future_planner}
        </h2>
        <form onSubmit={addGoal} className="grid grid-cols-1 sm:grid-cols-4 gap-3 items-end">
          <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Goal Name" className="rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-xs text-white" />
          <input type="number" value={target} onChange={(e) => setTarget(Number(e.target.value))} placeholder="Target Today ₹" className="rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-xs text-white" />
          <input type="number" min="1" value={years} onChange={(e) => setYears(Number(e.target.value))} placeholder="Years" className="rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-xs text-white" />
          <button type="submit" className="px-4 py-2 rounded-xl bg-[#00ff9d] text-[#040812] font-bold text-xs cursor-pointer">+ Add Financial Goal</button>
        </form>

        <div className="space-y-2">
          {goals.map((g) => (
            <div key={g.id} className="p-3 rounded-xl bg-black/35 border border-white/10 text-xs flex flex-wrap justify-between gap-2">
              <div>
                <strong className="text-white">{g.title}</strong> ({g.target_years}Y)
                <div className="text-slate-400">Inflation-adjusted target: {formatINR(g.plan.inflation_adjusted_target_inr)}</div>
              </div>
              <div className="text-[#00ff9d] font-term font-bold">
                Required SIP: {formatINR(g.plan.required_monthly_sip_inr)}/mo
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Retirement + Backtesting */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="glass-panel rounded-2xl p-5 space-y-3">
          <h3 className="text-sm font-bold text-cyan-300">Retirement Projection ({t.estimateLabel})</h3>
          <div className="flex gap-2 text-xs">
            <input type="number" value={curAge} onChange={(e) => setCurAge(Number(e.target.value))} className="w-20 rounded-lg bg-black/50 border border-white/15 px-2 py-1.5" title="Current Age" />
            <input type="number" value={retAge} onChange={(e) => setRetAge(Number(e.target.value))} className="w-20 rounded-lg bg-black/50 border border-white/15 px-2 py-1.5" title="Retire Age" />
            <input type="number" value={expMonthly} onChange={(e) => setExpMonthly(Number(e.target.value))} className="flex-1 rounded-lg bg-black/50 border border-white/15 px-2 py-1.5" title="Monthly Expense Today" />
            <button type="button" onClick={runRetirement} className="px-3 py-1.5 rounded-lg bg-cyan-400 text-[#040812] font-bold cursor-pointer">Calc</button>
          </div>
          {retRes && (
            <div className="text-xs space-y-1 font-term pt-1">
              <div>Target Corpus: <strong className="text-[#00ff9d]">{formatINR(retRes.target_retirement_corpus_inr)}</strong></div>
              <div>Monthly Expense @ Age {retAge}: <strong className="text-amber-300">{formatINR(retRes.monthly_expense_at_retirement_inr)}</strong></div>
              <div>Required Monthly SIP: <strong className="text-cyan-300">{formatINR(retRes.required_monthly_sip_inr)}</strong></div>
            </div>
          )}
        </div>

        <div className="glass-panel rounded-2xl p-5 space-y-3">
          <h3 className="text-sm font-bold text-[#00ff9d]">10-Year Historical SIP Backtest (₹5,000/mo)</h3>
          {backtestRes && (
            <div className="text-xs space-y-1 font-term">
              <div>Benchmark: <span className="text-slate-300">{backtestRes.benchmark_name}</span></div>
              <div>SIP Total Invested: <strong className="text-cyan-300">{formatINR(backtestRes.sip_total_invested_inr)}</strong></div>
              <div>SIP Historical Simulation Value: <strong className="text-[#00ff9d]">{formatINR(backtestRes.sip_ending_value_inr)}</strong></div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export function MarketIntelligenceSection({ language }: { language: LanguageCode }) {
  const t = TRANSLATIONS[language];
  const [macro, setMacro] = useState<any>(null);
  const [scan, setScan] = useState<any>(null);
  const [scanning, setScanning] = useState(false);

  useEffect(() => {
    apiRequest<any>("/api/market/macro").then(setMacro).catch(() => { });
    apiRequest<any>("/api/research/scanner/latest").then(setScan).catch(() => { });
  }, []);

  const runLiveScanner = async () => {
    setScanning(true);
    try {
      const res = await apiRequest<any>("/api/research/scanner/run", {
        method: "POST",
        body: JSON.stringify({
          seed_symbols: ["TCS.NS", "HDFCBANK.NS", "INFY.NS", "ITC.NS"],
          seed_scheme_codes: ["120716", "122639"],
        }),
      });
      setScan(res);
    } finally {
      setScanning(false);
    }
  };

  return (
    <div className="space-y-5">
      {/* Module 5: Investment Opportunity Scanner */}
      <div className="glass-panel rounded-2xl p-5 space-y-4">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <div>
            <h2 className="text-lg font-bold text-white flex items-center gap-2">
              <Globe2 className="w-5 h-5 text-[#00ff9d]" />
              {t.nav.market_intelligence} & Opportunity Scanner
            </h2>
            <p className="text-xs text-slate-400 mt-0.5">{scan?.methodology_note}</p>
          </div>
          <button
            type="button"
            disabled={scanning}
            onClick={runLiveScanner}
            className="px-4 py-2 rounded-xl bg-[#00ff9d] text-[#040812] font-bold text-xs cursor-pointer"
          >
            {scanning ? "Scanning..." : "Run Live Fundamental & MF Scan"}
          </button>
        </div>

        {scan?.data_notice && <div className="text-xs text-amber-300">{scan.data_notice}</div>}

        {scan?.shortlists && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            {[
              ["Financially Healthy Companies", scan.shortlists.financially_healthy_companies],
              ["Attractive Valuations", scan.shortlists.attractive_valuations],
              ["Consistent Cash Flow", scan.shortlists.consistent_cash_flow],
              ["Suitable Direct Growth Mutual Funds", scan.shortlists.suitable_mutual_funds],
              ["Diversification Opportunities", scan.shortlists.diversification_opportunities],
              ["Emerging Financial Risks", scan.shortlists.emerging_financial_risks],
            ].map(([label, list]: any) => (
              <div key={label} className="p-3.5 rounded-xl bg-black/35 border border-white/10 space-y-1.5">
                <div className="font-bold text-cyan-300">{label}</div>
                {(list || []).length === 0 ? (
                  <div className="text-slate-500">None in current verified cache.</div>
                ) : (
                  (list || []).map((item: any, idx: number) => (
                    <div key={idx} className="p-2 rounded bg-white/5">
                      <strong className="text-[#00ff9d]">{item.company_name || item.scheme_name}</strong>
                      <div className="text-slate-300">{item.reason}</div>
                    </div>
                  ))
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Macro Benchmarks + Official Portals */}
      <div className="glass-panel rounded-2xl p-5 space-y-4">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <h3 className="text-sm font-bold text-white">Macro Reference & Official Portals</h3>
          <span className="text-[11px] font-term text-amber-300">REFERENCE BENCHMARKS + OFFICIAL PORTALS</span>
        </div>

        {macro && (
          <>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs">
              <div className="p-3.5 rounded-xl bg-black/40 border border-white/10">RBI Repo Rate Ref: <strong className="block text-[#00ff9d] font-term text-base">{macro.indicators.rbi_repo_rate_pct}%</strong></div>
              <div className="p-3.5 rounded-xl bg-black/40 border border-white/10">India CPI Inflation Ref: <strong className="block text-amber-300 font-term text-base">{macro.indicators.india_cpi_inflation_pct}%</strong></div>
              <div className="p-3.5 rounded-xl bg-black/40 border border-white/10">10Y G-Sec Yield Ref: <strong className="block text-cyan-300 font-term text-base">{macro.indicators.india_10y_gsec_yield_pct}%</strong></div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="p-4 rounded-xl bg-black/35 border border-white/10 space-y-2">
                <div className="text-xs font-bold text-cyan-300">Official Indian Regulatory & Exchange Portals</div>
                {macro.official_portals.map((p: any) => (
                  <a key={p.url} href={p.url} target="_blank" rel="noreferrer" className="block text-xs text-[#00ff9d] hover:underline font-term">
                    → {p.name} ({p.url})
                  </a>
                ))}
              </div>
              <div className="p-4 rounded-xl bg-black/35 border border-white/10 space-y-1.5">
                <div className="text-xs font-bold text-amber-300">IPO & Dividend Safety Checklist</div>
                {(macro.indicators.upcoming_ipos_reference?.[0]?.checklist || []).map((c: string) => (
                  <div key={c} className="text-xs text-slate-300">• {c}</div>
                ))}
              </div>
            </div>
          </>
        )}
      </div>
    </div>
  );
}

export function FraudCenterSection({ language }: { language: LanguageCode }) {
  const t = TRANSLATIONS[language];
  const [text, setText] = useState("");
  const [res, setRes] = useState<any>(null);

  const scan = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!text.trim()) return;
    const data = await apiRequest<any>("/api/ai/scam-check", {
      method: "POST",
      body: JSON.stringify({ message_text: text, language }),
    });
    setRes(data);
  };

  return (
    <div className="glass-panel rounded-2xl p-5 space-y-4">
      <h2 className="text-lg font-bold text-white flex items-center gap-2">
        <AlertOctagon className="w-5 h-5 text-rose-400" />
        {t.nav.fraud_center}
      </h2>
      <p className="text-xs text-slate-300">
        Paste any suspicious WhatsApp/Telegram stock tip, SMS link, or &ldquo;guaranteed return&rdquo; offer to check for financial fraud patterns.
      </p>

      <form onSubmit={scan} className="space-y-3">
        <textarea
          rows={3}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Example: Join VIP Telegram group for 100% guaranteed return and double money in 15 days..."
          className="w-full rounded-xl bg-black/50 border border-white/15 px-3.5 py-2.5 text-sm text-white"
        />
        <button type="submit" className="px-5 py-2.5 rounded-xl bg-rose-500 text-white font-bold text-xs cursor-pointer">
          Scan for Scam & SEBI Red Flags
        </button>
      </form>

      {res && (
        <div className={`p-4 rounded-xl border space-y-2 ${res.is_scam_risk ? "bg-rose-500/15 border-rose-400/50" : "bg-emerald-500/10 border-emerald-400/30"}`}>
          <div className="text-sm font-bold text-white">
            Verdict: <span className={res.is_scam_risk ? "text-rose-300" : "text-[#00ff9d]"}>{res.verdict}</span>
          </div>
          <div className="text-xs text-slate-200">{res.fraud_agent?.summary}</div>
          <div className="space-y-1 pt-1">
            {(res.checklist || []).map((c: string) => (
              <div key={c} className="text-xs text-slate-300">• {c}</div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

export function AiExpertRoomSection({ language }: { language: LanguageCode }) {
  const t = TRANSLATIONS[language];
  const [topic, setTopic] = useState("TCS.NS");
  const [assetType, setAssetType] = useState("stock");
  const [amount, setAmount] = useState(5000);
  const [horizon, setHorizon] = useState(7);
  const [allowDemo, setAllowDemo] = useState(true);
  const [loading, setLoading] = useState(false);
  const [report, setReport] = useState<any>(null);

  const runEval = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    setLoading(true);
    try {
      const endpoint =
        assetType === "stock" || assetType === "mutual_fund"
          ? "/api/research/decide"
          : "/api/ai/evaluate";
      const bodyPayload =
        endpoint === "/api/research/decide"
          ? {
            asset_type: assetType,
            symbol_or_code: topic,
            proposed_amount_inr: Number(amount),
            horizon_years: Number(horizon),
            language,
          }
          : {
            symbol_or_topic: topic,
            asset_type: assetType,
            proposed_amount_inr: Number(amount),
            horizon_years: Number(horizon),
            language,
            allow_demo_fallback: allowDemo,
          };
      const res = await apiRequest<any>(endpoint, {
        method: "POST",
        body: JSON.stringify(bodyPayload),
      });
      setReport(res.decision);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    runEval();
  }, []);

  return (
    <div className="space-y-5">
      <div className="glass-panel rounded-2xl p-5 space-y-4">
        <h2 className="text-lg font-bold text-white flex items-center gap-2">
          <Cpu className="w-5 h-5 text-[#00ff9d]" />
          {t.nav.ai_expert_room} — 9-Gate Central Decision Engine
        </h2>

        <form onSubmit={runEval} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 items-end">
          <div>
            <label className="block text-xs text-slate-300 mb-1">Symbol / Topic</label>
            <input value={topic} onChange={(e) => setTopic(e.target.value)} className="w-full rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-xs text-white font-term" />
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1">Asset Type</label>
            <select value={assetType} onChange={(e) => setAssetType(e.target.value)} className="w-full rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-xs text-white">
              <option value="stock">Stock</option>
              <option value="mutual_fund">Mutual Fund</option>
              <option value="sip">SIP Plan</option>
              <option value="gold">Gold</option>
              <option value="fd">Fixed Deposit</option>
            </select>
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1">Amount ₹ / Horizon (Y)</label>
            <div className="flex gap-1.5">
              <input type="number" value={amount} onChange={(e) => setAmount(Number(e.target.value))} className="w-1/2 rounded-xl bg-black/50 border border-white/15 px-2 py-2 text-xs text-white" />
              <input type="number" value={horizon} onChange={(e) => setHorizon(Number(e.target.value))} className="w-1/2 rounded-xl bg-black/50 border border-white/15 px-2 py-2 text-xs text-white" />
            </div>
          </div>
          <label className="flex items-center gap-2 text-xs text-slate-300 pb-2">
            <input type="checkbox" checked={allowDemo} onChange={(e) => setAllowDemo(e.target.checked)} />
            Demo Fallback
          </label>
          <button disabled={loading} type="submit" className="px-4 py-2.5 rounded-xl bg-[#00ff9d] text-[#040812] font-bold text-xs cursor-pointer">
            {loading ? "..." : t.evaluateBtn}
          </button>
        </form>
      </div>

      {report && (
        <>
          {/* Central Verdict + 9 Gates */}
          <div className="glass-panel rounded-2xl p-5 space-y-4">
            <div className="flex items-center justify-between flex-wrap gap-2">
              <div>
                <div className="text-[11px] font-term text-cyan-300">FINAL PERSONALIZED INVESTMENT DECISION</div>
                <div className="text-xl sm:text-2xl font-cyber font-bold text-[#00ff9d]">
                  {report.final_decision_label || report.verdict}
                </div>
              </div>
              {report.safety_veto_triggered && (
                <span className="px-3 py-1 rounded-lg bg-rose-500/20 border border-rose-400/40 text-rose-200 text-xs font-term">
                  CRITICAL SAFETY VETO ACTIVE
                </span>
              )}
            </div>
            <p className="text-sm text-white">{report.plain_language_summary}</p>
            <EvidencePairCards supporting={report.supporting_evidence} opposing={report.opposing_evidence} />
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
              {report.gates.map((g: any) => (
                <div key={g.gate_number} className="p-3 rounded-xl bg-black/40 border border-white/10 text-xs">
                  <div className="flex items-center justify-between font-bold">
                    <span className="text-slate-200">G{g.gate_number}. {g.gate_name}</span>
                    {g.status === "PASS" ? (
                      <CheckCircle2 className="w-4 h-4 text-[#00ff9d]" />
                    ) : g.status === "WARN" ? (
                      <AlertTriangle className="w-4 h-4 text-amber-400" />
                    ) : (
                      <XCircle className="w-4 h-4 text-rose-400" />
                    )}
                  </div>
                  <div className="text-slate-400 mt-1">{g.reason}</div>
                </div>
              ))}
            </div>
            <div className="text-[11px] text-slate-400 border-t border-white/10 pt-2">{report.disclaimer}</div>
          </div>

          {/* 10-Question Beginner Report */}
          <BeginnerTenQuestionsPanel report={report.beginner_ten_qa_report} language={language} />

          {/* 10 Specialist Agents */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {report.agent_reports.map((a: any) => (
              <div key={a.agent_id} className="glass-panel rounded-2xl p-4 space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <div className="text-xs font-bold text-[#00ff9d]">
                    Agent {a.agent_number}: {a.agent_name}
                  </div>
                  <span className="text-[10px] font-term px-2 py-0.5 rounded bg-white/10 text-cyan-200">
                    {a.stance} • {Math.round(a.confidence * 100)}%
                  </span>
                </div>
                <p className="text-xs text-white font-medium">{a.summary}</p>
                <p className="text-xs text-slate-300">{a.detailed_explanation}</p>
                <div className="text-[10px] font-term text-slate-400">
                  Freshness: {a.data_freshness}
                  {a.limitations?.[0] ? ` • Limit: ${a.limitations[0]}` : ""}
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
