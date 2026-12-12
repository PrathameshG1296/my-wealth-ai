"use client";

import React, { useState } from "react";
import { ShieldCheck, Lock, Fingerprint, KeyRound, Globe, AlertTriangle, CheckCircle2 } from "lucide-react";
import { apiRequest } from "@/lib/api";
import { LANGUAGE_LABELS, LanguageCode, TRANSLATIONS } from "@/lib/i18n";
import { isWebAuthnSupported, unlockWithBiometrics } from "@/lib/webauthn";

export function LanguageGate({
  language,
  onSelect,
  onContinue,
}: {
  language: LanguageCode;
  onSelect: (l: LanguageCode) => void;
  onContinue: () => void;
}) {
  const t = TRANSLATIONS[language];
  return (
    <div className="min-h-screen flex items-center justify-center p-4">
      <div className="glass-panel max-w-xl w-full rounded-2xl p-6 sm:p-8 space-y-6 neon-glow">
        <div className="flex items-center gap-3">
          <div className="w-11 h-11 rounded-xl bg-[#00ff9d]/15 border border-[#00ff9d]/40 flex items-center justify-center text-[#00ff9d]">
            <Globe className="w-6 h-6" />
          </div>
          <div>
            <h1 className="font-cyber text-xl text-[#00ff9d] tracking-wider">{t.appName}</h1>
            <p className="text-[11px] font-term text-cyan-300/80">{t.tagline}</p>
          </div>
        </div>

        <div className="space-y-2">
          <h2 className="text-lg font-semibold text-white">{t.chooseLanguageTitle}</h2>
          <p className="text-sm text-slate-300">{t.chooseLanguageSubtitle}</p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          {(["hi", "mr", "en"] as LanguageCode[]).map((code) => (
            <button
              key={code}
              type="button"
              onClick={() => onSelect(code)}
              className={`p-4 rounded-xl border text-left transition-all ${
                language === code
                  ? "border-[#00ff9d] bg-[#00ff9d]/15 text-[#00ff9d] shadow-[0_0_15px_rgba(0,255,157,0.2)]"
                  : "border-white/10 bg-black/30 text-slate-300 hover:border-cyan-400/40"
              }`}
            >
              <div className="text-base font-bold">{LANGUAGE_LABELS[code]}</div>
              <div className="text-xs opacity-75 mt-1">
                {code === "hi" ? "डिफ़ॉल्ट भाषा" : code === "mr" ? "संपूर्ण मराठी" : "Full English"}
              </div>
            </button>
          ))}
        </div>

        <button
          type="button"
          onClick={onContinue}
          className="w-full py-3 rounded-xl bg-[#00ff9d] text-[#040812] font-bold hover:bg-[#33ffb0] transition cursor-pointer"
        >
          {t.continueBtn} →
        </button>
      </div>
    </div>
  );
}

export function OwnerRegistrationScreen({
  language,
  onLanguageChange,
  onRegistered,
}: {
  language: LanguageCode;
  onLanguageChange: (l: LanguageCode) => void;
  onRegistered: () => void;
}) {
  const t = TRANSLATIONS[language];
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [pin, setPin] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [recoveryCodes, setRecoveryCodes] = useState<string[] | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await apiRequest<{ recovery_codes: string[] }>("/api/auth/register-owner", {
        method: "POST",
        body: JSON.stringify({
          full_name: fullName,
          email,
          password,
          pin,
          preferred_language: language,
          device_name: typeof navigator !== "undefined" ? navigator.userAgent.slice(0, 60) : "Owner Browser",
        }),
      });
      setRecoveryCodes(res.recovery_codes);
    } catch (err: any) {
      setError(err.message || "Registration failed");
    } finally {
      setLoading(false);
    }
  };

  if (recoveryCodes) {
    return (
      <div className="min-h-screen flex items-center justify-center p-4">
        <div className="glass-panel max-w-xl w-full rounded-2xl p-6 sm:p-8 space-y-5 border-amber-400/40">
          <div className="flex items-center gap-3 text-amber-300">
            <KeyRound className="w-7 h-7" />
            <h2 className="text-lg font-bold">{t.recoveryCodesTitle}</h2>
          </div>
          <p className="text-sm text-slate-300">{t.recoveryCodesWarn}</p>
          <div className="grid grid-cols-2 gap-2.5 bg-black/50 p-4 rounded-xl border border-emerald-500/25 font-term text-sm text-[#00ff9d]">
            {recoveryCodes.map((c) => (
              <div key={c} className="px-3 py-2 rounded bg-white/5 text-center select-all">
                {c}
              </div>
            ))}
          </div>
          <button
            type="button"
            onClick={onRegistered}
            className="w-full py-3 rounded-xl bg-[#00ff9d] text-[#040812] font-bold hover:bg-[#33ffb0] transition cursor-pointer"
          >
            {t.savedCodesBtn}
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex items-center justify-center p-4">
      <div className="glass-panel max-w-lg w-full rounded-2xl p-6 sm:p-8 space-y-5">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2.5">
            <ShieldCheck className="w-7 h-7 text-[#00ff9d]" />
            <div>
              <h1 className="font-cyber text-lg text-[#00ff9d]">{t.appName}</h1>
              <p className="text-[10px] font-term text-cyan-300">{t.tagline}</p>
            </div>
          </div>
          <select
            aria-label="Language"
            value={language}
            onChange={(e) => onLanguageChange(e.target.value as LanguageCode)}
            className="bg-black/50 border border-cyan-500/30 rounded-lg px-2.5 py-1 text-xs text-cyan-200"
          >
            <option value="hi">हिंदी</option>
            <option value="mr">मराठी</option>
            <option value="en">English</option>
          </select>
        </div>

        <div className="space-y-1">
          <h2 className="text-base font-bold text-white">{t.ownerSetupTitle}</h2>
          <p className="text-xs text-slate-300">{t.ownerSetupSubtitle}</p>
          <p className="text-[11px] text-emerald-300/90 font-term">{t.noPublicSignupNote}</p>
        </div>

        {error && (
          <div className="p-3 rounded-lg bg-red-500/15 border border-red-400/40 text-red-200 text-xs flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-3.5">
          <div>
            <label className="block text-xs text-slate-300 mb-1">{t.fullName}</label>
            <input
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full rounded-xl bg-black/50 border border-white/15 px-3.5 py-2.5 text-sm text-white focus:border-[#00ff9d] outline-none"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1">{t.email}</label>
            <input
              required
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded-xl bg-black/50 border border-white/15 px-3.5 py-2.5 text-sm text-white focus:border-[#00ff9d] outline-none"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1">{t.password}</label>
            <input
              required
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-xl bg-black/50 border border-white/15 px-3.5 py-2.5 text-sm text-white focus:border-[#00ff9d] outline-none"
            />
          </div>
          <div>
            <label className="block text-xs text-slate-300 mb-1">{t.pin6Digit}</label>
            <input
              required
              inputMode="numeric"
              maxLength={6}
              pattern="\d{6}"
              type="password"
              value={pin}
              onChange={(e) => setPin(e.target.value.replace(/\D/g, "").slice(0, 6))}
              className="w-full rounded-xl bg-black/50 border border-white/15 px-3.5 py-2.5 text-sm text-white tracking-[0.4em] font-term focus:border-[#00ff9d] outline-none"
            />
          </div>
          <button
            disabled={loading}
            type="submit"
            className="w-full py-3 rounded-xl bg-[#00ff9d] text-[#040812] font-bold hover:bg-[#33ffb0] disabled:opacity-50 transition cursor-pointer"
          >
            {loading ? "..." : t.createVaultBtn}
          </button>
        </form>
      </div>
    </div>
  );
}

export function LoginScreen({
  language,
  onLanguageChange,
  onLoggedIn,
}: {
  language: LanguageCode;
  onLanguageChange: (l: LanguageCode) => void;
  onLoggedIn: () => void;
}) {
  const t = TRANSLATIONS[language];
  const [mode, setMode] = useState<"login" | "recover">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [recoveryCode, setRecoveryCode] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await apiRequest("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({
          email,
          password,
          device_name: typeof navigator !== "undefined" ? navigator.userAgent.slice(0, 60) : "Owner Browser",
        }),
      });
      onLoggedIn();
    } catch (err: any) {
      setError(err.message || "Sign in failed");
    } finally {
      setLoading(false);
    }
  };

  const handleRecover = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setMsg("");
    setLoading(true);
    try {
      const res = await apiRequest<{ message: string }>("/api/auth/recover-password", {
        method: "POST",
        body: JSON.stringify({ email, recovery_code: recoveryCode, new_password: newPassword }),
      });
      setMsg(res.message);
      setMode("login");
      setPassword("");
    } catch (err: any) {
      setError(err.message || "Recovery failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4">
      <div className="glass-panel max-w-md w-full rounded-2xl p-6 sm:p-8 space-y-5">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <Lock className="w-6 h-6 text-[#00ff9d]" />
            <div>
              <h1 className="font-cyber text-lg text-[#00ff9d]">{t.appName}</h1>
              <p className="text-[10px] font-term text-cyan-300">{t.tagline}</p>
            </div>
          </div>
          <select
            aria-label="Language"
            value={language}
            onChange={(e) => onLanguageChange(e.target.value as LanguageCode)}
            className="bg-black/50 border border-cyan-500/30 rounded-lg px-2 py-1 text-xs text-cyan-200"
          >
            <option value="hi">हिंदी</option>
            <option value="mr">मराठी</option>
            <option value="en">English</option>
          </select>
        </div>

        <h2 className="text-base font-bold text-white">{mode === "login" ? t.loginTitle : t.recoverTitle}</h2>

        {msg && (
          <div className="p-3 rounded-lg bg-emerald-500/15 border border-emerald-400/40 text-emerald-200 text-xs flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 shrink-0" />
            <span>{msg}</span>
          </div>
        )}
        {error && (
          <div className="p-3 rounded-lg bg-red-500/15 border border-red-400/40 text-red-200 text-xs flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {mode === "login" ? (
          <form onSubmit={handleLogin} className="space-y-3.5">
            <div>
              <label className="block text-xs text-slate-300 mb-1">{t.email}</label>
              <input
                required
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full rounded-xl bg-black/50 border border-white/15 px-3.5 py-2.5 text-sm text-white focus:border-[#00ff9d] outline-none"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-300 mb-1">{t.password}</label>
              <input
                required
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full rounded-xl bg-black/50 border border-white/15 px-3.5 py-2.5 text-sm text-white focus:border-[#00ff9d] outline-none"
              />
            </div>
            <button
              disabled={loading}
              type="submit"
              className="w-full py-3 rounded-xl bg-[#00ff9d] text-[#040812] font-bold hover:bg-[#33ffb0] disabled:opacity-50 transition cursor-pointer"
            >
              {loading ? "..." : t.signInBtn}
            </button>
            <button
              type="button"
              onClick={() => setMode("recover")}
              className="w-full text-xs text-cyan-300 hover:underline pt-1"
            >
              {t.forgotPasswordBtn}
            </button>
          </form>
        ) : (
          <form onSubmit={handleRecover} className="space-y-3.5">
            <div>
              <label className="block text-xs text-slate-300 mb-1">{t.email}</label>
              <input
                required
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full rounded-xl bg-black/50 border border-white/15 px-3.5 py-2.5 text-sm text-white focus:border-[#00ff9d] outline-none"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-300 mb-1">{t.recoveryCodeLabel}</label>
              <input
                required
                value={recoveryCode}
                onChange={(e) => setRecoveryCode(e.target.value)}
                placeholder="MWA-XXXX-XXXX"
                className="w-full rounded-xl bg-black/50 border border-white/15 px-3.5 py-2.5 text-sm font-term text-white focus:border-[#00ff9d] outline-none"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-300 mb-1">{t.newPasswordLabel}</label>
              <input
                required
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                className="w-full rounded-xl bg-black/50 border border-white/15 px-3.5 py-2.5 text-sm text-white focus:border-[#00ff9d] outline-none"
              />
            </div>
            <button
              disabled={loading}
              type="submit"
              className="w-full py-3 rounded-xl bg-cyan-400 text-[#040812] font-bold hover:bg-cyan-300 transition cursor-pointer"
            >
              {loading ? "..." : t.resetPasswordBtn}
            </button>
            <button
              type="button"
              onClick={() => setMode("login")}
              className="w-full text-xs text-slate-300 hover:underline"
            >
              {t.backToLoginBtn}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}

export function PinLockScreen({
  language,
  biometricEnabled,
  onUnlocked,
  onLogout,
}: {
  language: LanguageCode;
  biometricEnabled: boolean;
  onUnlocked: () => void;
  onLogout: () => void;
}) {
  const t = TRANSLATIONS[language];
  const [pin, setPin] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleVerifyPin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await apiRequest("/api/auth/verify-pin", {
        method: "POST",
        body: JSON.stringify({ pin }),
      });
      onUnlocked();
    } catch (err: any) {
      setError(err.message || "Wrong PIN");
      setPin("");
    } finally {
      setLoading(false);
    }
  };

  const handleBiometric = async () => {
    setError("");
    try {
      await unlockWithBiometrics();
      onUnlocked();
    } catch (err: any) {
      setError(err.message || "Biometric unlock failed");
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4">
      <div className="glass-panel max-w-sm w-full rounded-2xl p-6 sm:p-8 space-y-5 text-center neon-glow">
        <div className="w-14 h-14 mx-auto rounded-2xl bg-[#00ff9d]/15 border border-[#00ff9d]/40 flex items-center justify-center text-[#00ff9d]">
          <Lock className="w-7 h-7" />
        </div>
        <div>
          <h2 className="text-lg font-bold text-white">{t.pinLockTitle}</h2>
          <p className="text-xs text-slate-300 mt-1">{t.pinLockSubtitle}</p>
        </div>

        {error && (
          <div className="p-2.5 rounded-lg bg-red-500/15 border border-red-400/40 text-red-200 text-xs">
            {error}
          </div>
        )}

        <form onSubmit={handleVerifyPin} className="space-y-4">
          <input
            autoFocus
            required
            inputMode="numeric"
            maxLength={6}
            type="password"
            value={pin}
            onChange={(e) => setPin(e.target.value.replace(/\D/g, "").slice(0, 6))}
            placeholder="••••••"
            className="w-full text-center rounded-xl bg-black/60 border border-emerald-500/35 px-4 py-3 text-xl tracking-[0.6em] font-term text-[#00ff9d] focus:border-[#00ff9d] outline-none"
          />
          <button
            disabled={loading || pin.length !== 6}
            type="submit"
            className="w-full py-3 rounded-xl bg-[#00ff9d] text-[#040812] font-bold hover:bg-[#33ffb0] disabled:opacity-50 transition cursor-pointer"
          >
            {t.unlockPinBtn}
          </button>
        </form>

        {biometricEnabled && isWebAuthnSupported() && (
          <button
            type="button"
            onClick={handleBiometric}
            className="w-full py-2.5 rounded-xl border border-cyan-400/40 bg-cyan-500/10 text-cyan-200 text-sm font-medium flex items-center justify-center gap-2 hover:bg-cyan-500/20 cursor-pointer"
          >
            <Fingerprint className="w-4 h-4" />
            {t.unlockBioBtn}
          </button>
        )}

        <button
          type="button"
          onClick={onLogout}
          className="text-xs text-slate-400 hover:text-white underline"
        >
          {t.logoutBtn}
        </button>
      </div>
    </div>
  );
}
