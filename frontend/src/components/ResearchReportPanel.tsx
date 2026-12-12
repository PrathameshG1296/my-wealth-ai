"use client";

import React from "react";
import { BookOpen, CheckCircle2, AlertTriangle, Volume2, ExternalLink } from "lucide-react";
import { LanguageCode, TRANSLATIONS } from "@/lib/i18n";
import { speakText } from "@/lib/voice";

export function ProvenanceBox({ provenance }: { provenance: any }) {
  if (!provenance) return null;
  return (
    <div className="p-3 rounded-xl bg-black/50 border border-cyan-500/25 text-[11px] font-term text-slate-300 space-y-1">
      <div>
        VERIFICATION: <strong className="text-[#00ff9d]">{provenance.verification_status}</strong> | DATA DATE:{" "}
        <strong className="text-cyan-300">{provenance.data_date || "DATA UNAVAILABLE"}</strong>
      </div>
      <div className="truncate">
        SOURCE:{" "}
        {provenance.source_url && String(provenance.source_url).startsWith("http") ? (
          <a href={String(provenance.source_url).split(" | ")[0]} target="_blank" rel="noreferrer" className="text-cyan-300 hover:underline inline-flex items-center gap-1">
            {String(provenance.source_url).split(" | ")[0]} <ExternalLink className="w-3 h-3" />
          </a>
        ) : (
          <span>{provenance.source_url || "DATA UNAVAILABLE"}</span>
        )}
      </div>
      <div>RETRIEVED AT: {provenance.retrieval_timestamp}</div>
    </div>
  );
}

export function EvidencePairCards({
  supporting,
  opposing,
}: {
  supporting?: string[];
  opposing?: string[];
}) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs">
      <div className="p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-400/30 space-y-1.5">
        <div className="font-bold text-[#00ff9d] flex items-center gap-1.5">
          <CheckCircle2 className="w-4 h-4" /> Supporting Evidence
        </div>
        {(supporting || []).length === 0 ? (
          <div className="text-slate-400">None recorded.</div>
        ) : (
          (supporting || []).map((s, i) => <div key={i} className="text-slate-200">• {s}</div>)
        )}
      </div>
      <div className="p-3.5 rounded-xl bg-amber-500/10 border border-amber-400/30 space-y-1.5">
        <div className="font-bold text-amber-300 flex items-center gap-1.5">
          <AlertTriangle className="w-4 h-4" /> Opposing Evidence & Risks
        </div>
        {(opposing || []).length === 0 ? (
          <div className="text-slate-400">None recorded.</div>
        ) : (
          (opposing || []).map((o, i) => <div key={i} className="text-slate-200">• {o}</div>)
        )}
      </div>
    </div>
  );
}

export function BeginnerTenQuestionsPanel({
  report,
  language,
}: {
  report: any;
  language: LanguageCode;
}) {
  const t = TRANSLATIONS[language];
  if (!report || !report.questions) return null;

  return (
    <div className="glass-panel rounded-2xl p-5 space-y-4">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <h3 className="text-sm sm:text-base font-bold text-[#00ff9d] flex items-center gap-2">
          <BookOpen className="w-4 h-4" />
          10-Point Beginner Report — {report.subject}
        </h3>
        <button
          type="button"
          onClick={() =>
            speakText(
              report.questions.map((q: any) => `${q.question}. ${q.answer}`).join(" "),
              language
            )
          }
          className="px-3 py-1 rounded-lg bg-cyan-500/15 border border-cyan-400/40 text-cyan-200 text-xs flex items-center gap-1.5 cursor-pointer"
        >
          <Volume2 className="w-3.5 h-3.5" />
          {t.speakBtn}
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {report.questions.map((q: any) => (
          <div key={q.number} className="p-3.5 rounded-xl bg-black/40 border border-white/10 space-y-1">
            <div className="text-xs font-bold text-cyan-300">{q.question}</div>
            <div className="text-xs text-slate-200 leading-relaxed">{q.answer}</div>
          </div>
        ))}
      </div>

      {report.glossary && (
        <details className="p-3 rounded-xl bg-black/30 border border-white/10 text-xs">
          <summary className="cursor-pointer font-bold text-slate-200">
            Simple Financial Terms Guide (Glossary)
          </summary>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 pt-3">
            {report.glossary.map((g: any) => (
              <div key={g.term} className="p-2.5 rounded-lg bg-white/5">
                <strong className="text-[#00ff9d]">{g.term}:</strong>{" "}
                <span className="text-slate-300">{g.simple_explanation}</span>
              </div>
            ))}
          </div>
        </details>
      )}
    </div>
  );
}
