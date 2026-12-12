"use client";

import React, { useEffect, useState } from "react";
import { Shield, Globe, Fingerprint, Laptop, Trash2, KeyRound, Volume2 } from "lucide-react";
import { apiRequest } from "@/lib/api";
import { LANGUAGE_LABELS, LanguageCode, TRANSLATIONS } from "@/lib/i18n";
import { speakText } from "@/lib/voice";
import { isWebAuthnSupported, registerBiometricPasskey } from "@/lib/webauthn";

export function SecuritySettingsSection({
  language,
  onSettingsChanged,
  onDeletedVault,
}: {
  language: LanguageCode;
  onSettingsChanged: () => void;
  onDeletedVault: () => void;
}) {
  const t = TRANSLATIONS[language];
  const [settings, setSettings] = useState<any>(null);
  const [devices, setDevices] = useState<any[]>([]);
  const [logs, setLogs] = useState<any[]>([]);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const [curPw, setCurPw] = useState("");
  const [newPin, setNewPin] = useState("");
  const [delPw, setDelPw] = useState("");
  const [delConfirm, setDelConfirm] = useState("");

  const load = () => {
    apiRequest<any>("/api/security/settings").then(setSettings).catch(() => {});
    apiRequest<any>("/api/security/devices").then((d) => setDevices(d.devices || [])).catch(() => {});
    apiRequest<any>("/api/security/logs").then((d) => setLogs(d.logs || [])).catch(() => {});
  };

  useEffect(() => {
    load();
  }, []);

  const updatePolicy = async (inactivityMins: number, lockBg: boolean) => {
    await apiRequest("/api/security/settings", {
      method: "PUT",
      body: JSON.stringify({ inactivity_lock_minutes: inactivityMins, lock_on_background: lockBg }),
    });
    setMsg("Security policy updated.");
    load();
    onSettingsChanged();
  };

  const handlePinChange = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    setMsg("");
    try {
      await apiRequest("/api/auth/set-pin", {
        method: "POST",
        body: JSON.stringify({ current_password: curPw, new_pin: newPin }),
      });
      setMsg("6-digit PIN updated.");
      setCurPw("");
      setNewPin("");
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const registerBio = async () => {
    setErr("");
    setMsg("");
    try {
      await registerBiometricPasskey();
      setMsg("Fingerprint / Face ID biometric passkey registered!");
      load();
      onSettingsChanged();
    } catch (e: any) {
      setErr(e.message);
    }
  };

  const logoutOthers = async () => {
    const res = await apiRequest<any>("/api/security/logout-others", { method: "POST" });
    setMsg(`Logged out ${res.revoked_count} other device(s).`);
    load();
  };

  const revokeOne = async (id: string) => {
    await apiRequest(`/api/security/devices/${id}/revoke`, { method: "POST" });
    load();
  };

  const deleteVault = async (e: React.FormEvent) => {
    e.preventDefault();
    setErr("");
    try {
      await apiRequest("/api/auth/account", {
        method: "DELETE",
        body: JSON.stringify({ password: delPw, confirmation_text: delConfirm }),
      });
      onDeletedVault();
    } catch (e: any) {
      setErr(e.message);
    }
  };

  return (
    <div className="space-y-5">
      <div className="glass-panel rounded-2xl p-5 space-y-4">
        <h2 className="text-lg font-bold text-white flex items-center gap-2">
          <Shield className="w-5 h-5 text-[#00ff9d]" />
          {t.nav.security}
        </h2>

        {msg && <div className="p-2.5 rounded-lg bg-emerald-500/15 text-emerald-200 text-xs">{msg}</div>}
        {err && <div className="p-2.5 rounded-lg bg-rose-500/15 text-rose-200 text-xs">{err}</div>}

        {settings && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
            <div className="p-4 rounded-xl bg-black/40 border border-white/10 space-y-2.5">
              <div className="font-bold text-cyan-300">Auto-Lock Policy</div>
              <div className="flex items-center justify-between">
                <span>Inactivity Lock Timeout (minutes)</span>
                <select
                  value={settings.inactivity_lock_minutes}
                  onChange={(e) => updatePolicy(Number(e.target.value), settings.lock_on_background)}
                  className="bg-black/60 border border-white/20 rounded-lg px-2.5 py-1 text-white"
                >
                  <option value={1}>1 min</option>
                  <option value={3}>3 min</option>
                  <option value={5}>5 min</option>
                  <option value={15}>15 min</option>
                  <option value={30}>30 min</option>
                </select>
              </div>
              <label className="flex items-center justify-between">
                <span>Lock when moved to background / tab hidden</span>
                <input
                  type="checkbox"
                  checked={settings.lock_on_background}
                  onChange={(e) => updatePolicy(settings.inactivity_lock_minutes, e.target.checked)}
                />
              </label>
              <div className="text-slate-400 font-term">
                Unused Recovery Codes Remaining: <strong className="text-[#00ff9d]">{settings.remaining_recovery_codes}</strong>
              </div>
            </div>

            <div className="p-4 rounded-xl bg-black/40 border border-white/10 space-y-2.5">
              <div className="font-bold text-cyan-300 flex items-center gap-1.5">
                <Fingerprint className="w-4 h-4" /> Biometric & 6-Digit PIN
              </div>
              {isWebAuthnSupported() ? (
                <button type="button" onClick={registerBio} className="px-3.5 py-2 rounded-xl bg-cyan-500/15 border border-cyan-400/40 text-cyan-200 text-xs cursor-pointer">
                  Register Fingerprint / Face ID on This Device
                </button>
              ) : (
                <div className="text-slate-400">WebAuthn biometrics not supported in this browser context.</div>
              )}

              <form onSubmit={handlePinChange} className="flex gap-2 pt-1">
                <input type="password" required placeholder="Current Password" value={curPw} onChange={(e) => setCurPw(e.target.value)} className="w-1/2 rounded-lg bg-black/60 border border-white/15 px-2.5 py-1.5 text-xs" />
                <input type="password" required maxLength={6} placeholder="New 6-digit PIN" value={newPin} onChange={(e) => setNewPin(e.target.value.replace(/\D/g, "").slice(0, 6))} className="w-1/3 rounded-lg bg-black/60 border border-white/15 px-2.5 py-1.5 text-xs font-term" />
                <button type="submit" className="px-3 py-1.5 rounded-lg bg-[#00ff9d] text-[#040812] font-bold text-xs cursor-pointer">
                  <KeyRound className="w-3.5 h-3.5" />
                </button>
              </form>
            </div>
          </div>
        )}
      </div>

      {/* Devices */}
      <div className="glass-panel rounded-2xl p-5 space-y-3">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <h3 className="text-sm font-bold text-white flex items-center gap-2">
            <Laptop className="w-4 h-4 text-cyan-300" /> Active Devices & Sessions
          </h3>
          <button type="button" onClick={logoutOthers} className="px-3 py-1.5 rounded-lg bg-amber-500/15 border border-amber-400/40 text-amber-200 text-xs cursor-pointer">
            Logout All Other Devices
          </button>
        </div>
        <div className="space-y-2">
          {devices.map((d) => (
            <div key={d.id} className="p-3 rounded-xl bg-black/35 border border-white/10 flex items-center justify-between gap-2 text-xs">
              <div>
                <div className="font-bold text-white">
                  {d.device_name} {d.is_current && <span className="text-[#00ff9d] font-term">(THIS DEVICE)</span>}
                </div>
                <div className="text-slate-400 font-term">IP: {d.ip_address || "local"} • {d.is_revoked ? "REVOKED" : "ACTIVE"}</div>
              </div>
              {!d.is_current && !d.is_revoked && (
                <button type="button" onClick={() => revokeOne(d.id)} className="text-rose-400 hover:underline cursor-pointer">Revoke</button>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* Security Activity Logs */}
      <div className="glass-panel rounded-2xl p-5 space-y-3">
        <h3 className="text-sm font-bold text-cyan-300">Security Activity Logs</h3>
        <div className="max-h-56 overflow-y-auto space-y-1.5 text-xs font-term">
          {logs.map((l) => (
            <div key={l.id} className="p-2 rounded bg-black/35 border border-white/5 flex justify-between gap-2">
              <span>
                <strong className={l.severity === "CRITICAL" ? "text-rose-400" : l.severity === "WARNING" ? "text-amber-300" : "text-[#00ff9d]"}>
                  [{l.event_type}]
                </strong>{" "}
                {l.detail}
              </span>
              <span className="text-slate-500 shrink-0">{l.created_at.slice(0, 19)}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Danger Zone: Vault Deletion */}
      <div className="glass-panel rounded-2xl p-5 border-rose-500/30 space-y-3">
        <h3 className="text-sm font-bold text-rose-400 flex items-center gap-2">
          <Trash2 className="w-4 h-4" /> Permanent Vault Deletion
        </h3>
        <form onSubmit={deleteVault} className="flex flex-wrap gap-2.5">
          <input type="password" required placeholder="Owner Password" value={delPw} onChange={(e) => setDelPw(e.target.value)} className="rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-xs text-white" />
          <input required placeholder="Type: DELETE MY VAULT" value={delConfirm} onChange={(e) => setDelConfirm(e.target.value)} className="rounded-xl bg-black/50 border border-white/15 px-3 py-2 text-xs text-white font-term" />
          <button type="submit" className="px-4 py-2 rounded-xl bg-rose-600 text-white font-bold text-xs cursor-pointer">Delete All My Data</button>
        </form>
      </div>
    </div>
  );
}

export function LanguageSettingsSection({
  language,
  onChangeLanguage,
}: {
  language: LanguageCode;
  onChangeLanguage: (l: LanguageCode) => void;
}) {
  const t = TRANSLATIONS[language];
  return (
    <div className="glass-panel rounded-2xl p-5 space-y-4">
      <h2 className="text-lg font-bold text-white flex items-center gap-2">
        <Globe className="w-5 h-5 text-[#00ff9d]" />
        {t.nav.language}
      </h2>
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        {(["hi", "mr", "en"] as LanguageCode[]).map((code) => (
          <button
            key={code}
            type="button"
            onClick={() => onChangeLanguage(code)}
            className={`p-4 rounded-xl border text-left transition cursor-pointer ${
              language === code ? "border-[#00ff9d] bg-[#00ff9d]/15 text-[#00ff9d]" : "border-white/10 bg-black/30 text-slate-300"
            }`}
          >
            <div className="font-bold">{LANGUAGE_LABELS[code]}</div>
          </button>
        ))}
      </div>
      <button
        type="button"
        onClick={() => speakText(t.disclaimerBanner, language)}
        className="px-4 py-2 rounded-xl bg-cyan-500/15 border border-cyan-400/40 text-cyan-200 text-xs flex items-center gap-2 cursor-pointer"
      >
        <Volume2 className="w-4 h-4" />
        Test Text-to-Speech ({LANGUAGE_LABELS[language]})
      </button>
    </div>
  );
}
