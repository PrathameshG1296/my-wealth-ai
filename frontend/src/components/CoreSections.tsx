"use client";

import React, { useEffect, useState } from "react";
import {
  ShieldAlert,
  Sparkles,
  Volume2,
  Mic,
  Wallet,
  UserCheck,
  BookOpen,
  Bell,
  CheckCircle2,
  ArrowRight,
} from "lucide-react";
import { apiRequest, formatINR } from "@/lib/api";
import { LanguageCode, SectionId, TRANSLATIONS } from "@/lib/i18n";
import { isVoiceRecognitionSupported, speakText, startVoiceInput, stopSpeaking } from "@/lib/voice";
import { AllocationDonutChart } from "./Charts";
import { CategoryResearchHub } from "./CategoryResearchHub";

export function HomeSection({
  language,
  ownerName,
  wealthSummary,
  onNavigate,
  onQuickAsk,
}: {
  language: LanguageCode;
  ownerName: string;
  wealthSummary: any;
  onNavigate: (s: SectionId) => void;
  onQuickAsk: (q: string) => void;
}) {
  const t = TRANSLATIONS[language];
  const [question, setQuestion] = useState("");
  const actual = wealthSummary?.actual_recorded || {};
  const ef = wealthSummary?.emergency_fund_assessment;

  const handleVoice = () => {
    startVoiceInput(
      language,
      (txt) => setQuestion(txt),
      () => {}
    );
  };

  return (
    <div className="space-y-6">
      {/* Cyber Welcome Banner */}
      <div className="glass-panel scan-bar rounded-2xl p-5 sm:p-6 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <div className="text-xs font-term text-[#00ff9d] uppercase tracking-widest">
            COMMAND CENTER ONLINE • {ownerName}
          </div>
          <h2 className="text-xl sm:text-2xl font-bold text-white mt-1">
            {language === "hi"
              ? "नमस्ते! आइए सरल भाषा में आपकी संपत्ति सुरक्षित और मजबूत बनाएं।"
              : language === "mr"
              ? "नमस्कार! सोप्या भाषेत तुमची संपत्ती सुरक्षित आणि भक्कम करूया."
              : "Welcome! Simple, safe, math-free wealth intelligence in Indian Rupees."}
          </h2>
          <p className="text-xs text-cyan-200/80 mt-1.5">{t.disclaimerBanner}</p>
        </div>

        <button
          type="button"
          onClick={() => onNavigate("ai_expert_room")}
          className="shrink-0 px-4 py-2.5 rounded-xl bg-[#00ff9d]/15 border border-[#00ff9d]/40 text-[#00ff9d] text-xs font-bold flex items-center gap-2 hover:bg-[#00ff9d]/25 cursor-pointer"
        >
          <Sparkles className="w-4 h-4" />
          {t.nav.ai_expert_room}
          <ArrowRight className="w-4 h-4" />
        </button>
      </div>

      {/* Category-First Investment Research System (22 Selectable Categories) */}
      <CategoryResearchHub language={language} />

      {/* Telemetry KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="glass-panel rounded-2xl p-4">
          <div className="text-[11px] font-term text-slate-400 uppercase">{t.actualLabel} • NET WORTH</div>
          <div className="text-2xl font-bold text-[#00ff9d] font-term mt-1">
            {formatINR(actual.net_worth_inr ?? 0)}
          </div>
          <div className="text-xs text-slate-400 mt-1">
            {t.nav.portfolio}: {formatINR(actual.portfolio_value_inr ?? 0)}
          </div>
        </div>

        <div className="glass-panel-cyan rounded-2xl p-4">
          <div className="text-[11px] font-term text-slate-400 uppercase">ACTIVE MONTHLY SIP</div>
          <div className="text-2xl font-bold text-[#00e5ff] font-term mt-1">
            {formatINR(actual.active_monthly_sip_inr ?? 0)}
          </div>
          <div className="text-xs text-slate-400 mt-1">
            {actual.goals_count ?? 0} {t.nav.future_planner}
          </div>
        </div>

        <div className="glass-panel rounded-2xl p-4">
          <div className="text-[11px] font-term text-slate-400 uppercase">EMERGENCY BUFFER</div>
          <div className="text-2xl font-bold text-white font-term mt-1">
            {ef ? `${ef.months_covered} mo` : "Not Set"}
          </div>
          <div className="text-xs text-amber-300 mt-1">
            {ef ? ef.status : t.nav.profile}
          </div>
        </div>

        <div className="glass-panel rounded-2xl p-4">
          <div className="text-[11px] font-term text-slate-400 uppercase">PORTFOLIO P&L</div>
          <div
            className={`text-2xl font-bold font-term mt-1 ${
              (actual.portfolio_pnl_inr ?? 0) >= 0 ? "text-[#00ff9d]" : "text-rose-400"
            }`}
          >
            {formatINR(actual.portfolio_pnl_inr ?? 0)}
          </div>
          <div className="text-xs text-slate-400 mt-1">{actual.holdings_count ?? 0} Assets</div>
        </div>
      </div>

      {/* Beginner AI Question Bar */}
      <div className="glass-panel rounded-2xl p-5 space-y-4">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-[#00ff9d]" />
            {t.nav.ai_research}
          </h3>
          {isVoiceRecognitionSupported() && (
            <button
              type="button"
              onClick={handleVoice}
              className="px-3 py-1.5 rounded-lg bg-cyan-500/15 border border-cyan-400/40 text-cyan-200 text-xs flex items-center gap-1.5 cursor-pointer"
            >
              <Mic className="w-3.5 h-3.5" />
              {t.voiceAskBtn}
            </button>
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (question.trim()) onQuickAsk(question.trim());
          }}
          className="flex flex-col sm:flex-row gap-2.5"
        >
          <input
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder={t.quickPrompts[0]}
            className="flex-1 rounded-xl bg-black/50 border border-white/15 px-4 py-2.5 text-sm text-white focus:border-[#00ff9d] outline-none"
          />
          <button
            type="submit"
            className="px-5 py-2.5 rounded-xl bg-[#00ff9d] text-[#040812] font-bold text-sm hover:bg-[#33ffb0] cursor-pointer"
          >
            {t.continueBtn}
          </button>
        </form>

        <div className="flex flex-wrap gap-2">
          {t.quickPrompts.map((qp) => (
            <button
              key={qp}
              type="button"
              onClick={() => onQuickAsk(qp)}
              className="text-xs px-3 py-1.5 rounded-full bg-white/5 border border-white/10 text-slate-200 hover:border-[#00ff9d]/50 hover:text-[#00ff9d] cursor-pointer"
            >
              {qp}
            </button>
          ))}
        </div>
      </div>

      {/* Onboarding Guide + Asset Allocation */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="glass-panel rounded-2xl p-5 space-y-3">
          <h3 className="text-sm font-bold text-cyan-300">{t.nav.education}</h3>
          <div className="space-y-2.5">
            {t.onboardingSteps.map((st) => (
              <div key={st.title} className="p-3 rounded-xl bg-black/35 border border-white/10">
                <div className="text-xs font-bold text-[#00ff9d]">{st.title}</div>
                <div className="text-xs text-slate-300 mt-1">{st.desc}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="glass-panel rounded-2xl p-5 space-y-3">
          <h3 className="text-sm font-bold text-[#00ff9d]">{t.nav.my_wealth}</h3>
          <AllocationDonutChart items={wealthSummary?.allocation?.allocation || []} />
        </div>
      </div>
    </div>
  );
}

export function MyWealthSection({ language, wealthSummary }: { language: LanguageCode; wealthSummary: any }) {
  const t = TRANSLATIONS[language];
  const a = wealthSummary?.actual_recorded || {};
  const overlap = wealthSummary?.overlap || { overlap_risk: "LOW", overlap_pairs: [], duplicate_symbols: [] };

  return (
    <div className="space-y-6">
      <div className="glass-panel rounded-2xl p-5">
        <div className="flex items-center gap-2 text-[#00ff9d] text-xs font-term uppercase mb-2">
          <Wallet className="w-4 h-4" />
          {t.actualLabel}
        </div>
        <h2 className="text-xl font-bold text-white mb-4">{t.nav.my_wealth}</h2>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div className="p-4 rounded-xl bg-black/40 border border-white/10">
            <div className="text-xs text-slate-400">Gross Assets</div>
            <div className="text-xl font-bold text-[#00ff9d] font-term mt-1">{formatINR(a.gross_assets_inr)}</div>
          </div>
          <div className="p-4 rounded-xl bg-black/40 border border-white/10">
            <div className="text-xs text-slate-400">Loans / Debt</div>
            <div className="text-xl font-bold text-rose-400 font-term mt-1">{formatINR(a.total_debt_inr)}</div>
          </div>
          <div className="p-4 rounded-xl bg-black/40 border border-[#00ff9d]/30">
            <div className="text-xs text-slate-400">Net Worth</div>
            <div className="text-xl font-bold text-white font-term mt-1">{formatINR(a.net_worth_inr)}</div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="glass-panel rounded-2xl p-5">
          <h3 className="text-sm font-bold text-white mb-3">Asset Allocation</h3>
          <AllocationDonutChart items={wealthSummary?.allocation?.allocation || []} />
        </div>
        <div className="glass-panel rounded-2xl p-5 space-y-3">
          <h3 className="text-sm font-bold text-cyan-300">Portfolio Overlap Detection</h3>
          <div className="text-xs font-term">
            Overlap Risk Level:{" "}
            <span className={overlap.overlap_risk === "HIGH" ? "text-rose-400 font-bold" : "text-[#00ff9d] font-bold"}>
              {overlap.overlap_risk}
            </span>
          </div>
          {overlap.overlap_pairs?.length > 0 ? (
            <div className="space-y-2">
              {overlap.overlap_pairs.map((p: any, i: number) => (
                <div key={i} className="p-3 rounded-xl bg-amber-500/10 border border-amber-400/30 text-xs">
                  <div className="font-bold text-amber-200">
                    {p.item_a} ↔ {p.item_b} (~{p.estimated_overlap_pct}%)
                  </div>
                  <div className="text-slate-300 mt-1">Shared: {(p.shared_typical_stocks || []).join(", ")}</div>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-slate-400">No major fund or stock duplication detected.</p>
          )}
        </div>
      </div>
    </div>
  );
}

export function ProfileSection({ language, onSaved }: { language: LanguageCode; onSaved: () => void }) {
  const t = TRANSLATIONS[language];
  const [form, setForm] = useState<any>({
    monthly_income_inr: "",
    monthly_expenses_inr: "",
    total_savings_inr: "",
    loans_emi_monthly_inr: "",
    total_debt_outstanding_inr: "",
    emergency_fund_inr: "",
    existing_investments_inr: "",
    monthly_investment_capacity_inr: "",
    investment_horizon_years: "",
    risk_tolerance: "moderate",
    private_notes: "",
  });
  const [assessment, setAssessment] = useState<any>(null);
  const [savedMsg, setSavedMsg] = useState("");

  useEffect(() => {
    apiRequest<any>("/api/profile").then((d) => {
      setForm({
        monthly_income_inr: d.monthly_income_inr ?? "",
        monthly_expenses_inr: d.monthly_expenses_inr ?? "",
        total_savings_inr: d.total_savings_inr ?? "",
        loans_emi_monthly_inr: d.loans_emi_monthly_inr ?? "",
        total_debt_outstanding_inr: d.total_debt_outstanding_inr ?? "",
        emergency_fund_inr: d.emergency_fund_inr ?? "",
        existing_investments_inr: d.existing_investments_inr ?? "",
        monthly_investment_capacity_inr: d.monthly_investment_capacity_inr ?? "",
        investment_horizon_years: d.investment_horizon_years ?? "",
        risk_tolerance: d.risk_tolerance || "moderate",
        private_notes: d.private_notes || "",
      });
      setAssessment(d);
    }).catch(() => {});
  }, []);

  const toNumOrNull = (v: any) => (v === "" || v === null ? null : Number(v));

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSavedMsg("");
    const res = await apiRequest<any>("/api/profile", {
      method: "PUT",
      body: JSON.stringify({
        monthly_income_inr: toNumOrNull(form.monthly_income_inr),
        monthly_expenses_inr: toNumOrNull(form.monthly_expenses_inr),
        total_savings_inr: toNumOrNull(form.total_savings_inr),
        loans_emi_monthly_inr: toNumOrNull(form.loans_emi_monthly_inr),
        total_debt_outstanding_inr: toNumOrNull(form.total_debt_outstanding_inr),
        emergency_fund_inr: toNumOrNull(form.emergency_fund_inr),
        existing_investments_inr: toNumOrNull(form.existing_investments_inr),
        monthly_investment_capacity_inr: toNumOrNull(form.monthly_investment_capacity_inr),
        investment_horizon_years: toNumOrNull(form.investment_horizon_years),
        risk_tolerance: form.risk_tolerance,
        private_notes: form.private_notes,
      }),
    });
    setAssessment(res);
    setSavedMsg("Profile saved & encrypted!");
    onSaved();
  };

  const fields = [
    ["monthly_income_inr", "Monthly Income (₹)"],
    ["monthly_expenses_inr", "Monthly Expenses (₹)"],
    ["total_savings_inr", "Bank & Cash Savings (₹)"],
    ["loans_emi_monthly_inr", "Monthly Loans / EMI (₹)"],
    ["total_debt_outstanding_inr", "Total Outstanding Debt (₹)"],
    ["emergency_fund_inr", "Emergency Fund (₹)"],
    ["existing_investments_inr", "Existing Investments (₹)"],
    ["monthly_investment_capacity_inr", "Monthly Invest Capacity (₹)"],
    ["investment_horizon_years", "Investment Horizon (Years)"],
  ];

  return (
    <div className="glass-panel rounded-2xl p-5 sm:p-6 space-y-5">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <div className="flex items-center gap-2">
          <UserCheck className="w-5 h-5 text-[#00ff9d]" />
          <h2 className="text-lg font-bold text-white">{t.nav.profile}</h2>
        </div>
        <span className="text-xs font-term text-cyan-300">All fields optional • Never invented</span>
      </div>

      {savedMsg && (
        <div className="p-3 rounded-xl bg-emerald-500/15 border border-emerald-400/40 text-emerald-200 text-xs flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4" />
          {savedMsg}
        </div>
      )}

      {assessment?.estimated_monthly_surplus_inr !== null && assessment?.estimated_monthly_surplus_inr !== undefined && (
        <div className="p-3.5 rounded-xl bg-black/40 border border-cyan-500/30 text-xs flex flex-wrap gap-6">
          <div>
            Estimated Monthly Surplus:{" "}
            <strong className="text-[#00ff9d]">{formatINR(assessment.estimated_monthly_surplus_inr)}</strong>
          </div>
          {assessment.emergency_fund_assessment && (
            <div>
              Emergency Coverage:{" "}
              <strong className="text-cyan-300">{assessment.emergency_fund_assessment.months_covered} months</strong> (
              {assessment.emergency_fund_assessment.status})
            </div>
          )}
        </div>
      )}

      <form onSubmit={handleSave} className="space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {fields.map(([key, label]) => (
            <div key={key}>
              <label className="block text-xs text-slate-300 mb-1">{label}</label>
              <input
                type="number"
                min="0"
                step="any"
                value={form[key]}
                onChange={(e) => setForm({ ...form, [key]: e.target.value })}
                placeholder="Optional"
                className="w-full rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-sm text-white focus:border-[#00ff9d] outline-none"
              />
            </div>
          ))}

          <div>
            <label className="block text-xs text-slate-300 mb-1">Risk Tolerance</label>
            <select
              value={form.risk_tolerance}
              onChange={(e) => setForm({ ...form, risk_tolerance: e.target.value })}
              className="w-full rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-sm text-white"
            >
              <option value="conservative">Conservative (Low Risk)</option>
              <option value="moderate">Moderate (Balanced)</option>
              <option value="growth">Growth (Long-Term Equity)</option>
            </select>
          </div>
        </div>

        <div>
          <label className="block text-xs text-slate-300 mb-1">Encrypted Private Notes (Fernet AES-Protected)</label>
          <textarea
            rows={2}
            value={form.private_notes}
            onChange={(e) => setForm({ ...form, private_notes: e.target.value })}
            className="w-full rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-sm text-white focus:border-[#00ff9d] outline-none"
          />
        </div>

        <button
          type="submit"
          className="px-6 py-2.5 rounded-xl bg-[#00ff9d] text-[#040812] font-bold text-sm hover:bg-[#33ffb0] cursor-pointer"
        >
          {t.saveBtn}
        </button>
      </form>
    </div>
  );
}

export function EducationSection({ language }: { language: LanguageCode }) {
  const t = TRANSLATIONS[language];
  const [lessons, setLessons] = useState<any[]>([]);

  useEffect(() => {
    apiRequest<{ lessons: any[] }>(`/api/education/lessons?lang=${language}`)
      .then((d) => setLessons(d.lessons))
      .catch(() => {});
  }, [language]);

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-bold text-white flex items-center gap-2">
          <BookOpen className="w-5 h-5 text-[#00ff9d]" />
          {t.nav.education}
        </h2>
        <button
          type="button"
          onClick={() => stopSpeaking()}
          className="text-xs px-3 py-1 rounded-lg border border-white/15 text-slate-300 cursor-pointer"
        >
          {t.stopSpeakBtn}
        </button>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {lessons.map((l) => (
          <div key={l.id} className="glass-panel rounded-2xl p-5 space-y-2.5">
            <div className="flex items-start justify-between gap-2">
              <h3 className="text-sm font-bold text-[#00ff9d]">{l.title}</h3>
              <button
                type="button"
                onClick={() => speakText(`${l.title}. ${l.summary}`, language)}
                className="shrink-0 p-1.5 rounded-lg bg-cyan-500/15 text-cyan-200 hover:bg-cyan-500/25 cursor-pointer"
                title={t.speakBtn}
              >
                <Volume2 className="w-4 h-4" />
              </button>
            </div>
            <p className="text-xs text-slate-200 leading-relaxed">{l.summary}</p>
            <div className="text-xs font-term text-cyan-300 bg-black/40 px-3 py-1.5 rounded-lg border border-cyan-500/20">
              {l.example_inr}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function NotificationsSection({ language }: { language: LanguageCode }) {
  const t = TRANSLATIONS[language];
  const [items, setItems] = useState<any[]>([]);

  const load = () => {
    apiRequest<{ notifications: any[] }>("/api/notifications")
      .then((d) => setItems(d.notifications))
      .catch(() => {});
  };
  useEffect(() => {
    load();
  }, []);

  const markRead = async (id: string) => {
    await apiRequest(`/api/notifications/${id}/read`, { method: "POST" });
    load();
  };

  return (
    <div className="glass-panel rounded-2xl p-5 space-y-4">
      <h2 className="text-lg font-bold text-white flex items-center gap-2">
        <Bell className="w-5 h-5 text-[#00ff9d]" />
        {t.nav.notifications}
      </h2>
      {items.length === 0 ? (
        <p className="text-xs text-slate-400">No notifications.</p>
      ) : (
        <div className="space-y-2.5">
          {items.map((n) => {
            const title = language === "hi" ? n.title_hi : language === "mr" ? n.title_mr : n.title_en;
            const msg = language === "hi" ? n.message_hi : language === "mr" ? n.message_mr : n.message_en;
            return (
              <div
                key={n.id}
                className={`p-3.5 rounded-xl border flex items-start justify-between gap-3 ${
                  n.is_read ? "bg-black/25 border-white/10 opacity-75" : "bg-[#00ff9d]/10 border-[#00ff9d]/30"
                }`}
              >
                <div>
                  <div className="text-xs font-bold text-white flex items-center gap-2">
                    <ShieldAlert className="w-3.5 h-3.5 text-[#00ff9d]" />
                    {title}
                  </div>
                  <p className="text-xs text-slate-300 mt-1">{msg}</p>
                </div>
                {!n.is_read && (
                  <button
                    type="button"
                    onClick={() => markRead(n.id)}
                    className="text-[11px] px-2.5 py-1 rounded bg-white/10 text-cyan-200 hover:bg-white/20 shrink-0 cursor-pointer"
                  >
                    OK
                  </button>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
