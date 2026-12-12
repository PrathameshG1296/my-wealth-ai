"use client";

import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  LayoutDashboard,
  Wallet,
  UserCheck,
  TrendingUp,
  Coins,
  Repeat,
  Briefcase,
  Bot,
  ShieldCheck,
  Compass,
  Globe2,
  AlertOctagon,
  Cpu,
  Gamepad2,
  BookOpen,
  FileText,
  Bell,
  Shield,
  Globe,
  Lock,
  LogOut,
  Menu,
  X,
} from "lucide-react";
import { apiRequest } from "@/lib/api";
import { ALL_SECTIONS, LanguageCode, SectionId, TRANSLATIONS } from "@/lib/i18n";
import { LanguageGate, LoginScreen, OwnerRegistrationScreen, PinLockScreen } from "@/components/AuthGates";
import {
  EducationSection,
  HomeSection,
  MyWealthSection,
  NotificationsSection,
  ProfileSection,
} from "@/components/CoreSections";
import {
  MutualFundsSection,
  PaperTradingSection,
  PortfolioSection,
  ReportsSection,
  SipManagerSection,
  StocksSection,
} from "@/components/MarketAndToolsSections";
import {
  AiExpertRoomSection,
  AiResearchSection,
  FraudCenterSection,
  FuturePlannerSection,
  MarketIntelligenceSection,
  RiskProtectionSection,
} from "@/components/IntelligenceSections";
import { LanguageSettingsSection, SecuritySettingsSection } from "@/components/SystemSections";

const SECTION_ICONS: Record<SectionId, React.ComponentType<{ className?: string }>> = {
  home: LayoutDashboard,
  my_wealth: Wallet,
  profile: UserCheck,
  stocks: TrendingUp,
  mutual_funds: Coins,
  sip_manager: Repeat,
  portfolio: Briefcase,
  ai_research: Bot,
  risk_protection: ShieldCheck,
  future_planner: Compass,
  market_intelligence: Globe2,
  fraud_center: AlertOctagon,
  ai_expert_room: Cpu,
  paper_trading: Gamepad2,
  education: BookOpen,
  reports: FileText,
  notifications: Bell,
  security: Shield,
  language: Globe,
};

interface BootstrapStatus {
  owner_exists: boolean;
  authenticated: boolean;
  locked: boolean;
  owner_name?: string;
  preferred_language: LanguageCode;
  onboarding_completed: boolean;
  has_pin: boolean;
  biometric_enabled: boolean;
  inactivity_lock_minutes?: number;
  lock_on_background?: boolean;
}

export default function MyWealthAiApp() {
  const [status, setStatus] = useState<BootstrapStatus | null>(null);
  const [language, setLanguage] = useState<LanguageCode>("hi");
  const [languagePickedFirstLaunch, setLanguagePickedFirstLaunch] = useState(false);
  const [activeSection, setActiveSection] = useState<SectionId>("home");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [wealthSummary, setWealthSummary] = useState<any>(null);
  const [pendingAiQuestion, setPendingAiQuestion] = useState<string>("");

  const lastActivityRef = useRef<number>(Date.now());

  const refreshStatus = useCallback(async () => {
    try {
      const s = await apiRequest<BootstrapStatus>("/api/auth/bootstrap-status");
      setStatus(s);
      if (s.preferred_language) {
        setLanguage(() => {
          if (typeof window !== "undefined" && localStorage.getItem("mwa_lang_picked")) {
            return (localStorage.getItem("mwa_lang_picked") as LanguageCode) || s.preferred_language;
          }
          return s.preferred_language;
        });
      }
      if (s.authenticated && !s.locked) {
        apiRequest<any>("/api/wealth/summary").then(setWealthSummary).catch(() => {});
      }
    } catch {
      setStatus({
        owner_exists: false,
        authenticated: false,
        locked: false,
        preferred_language: "hi",
        onboarding_completed: false,
        has_pin: false,
        biometric_enabled: false,
      });
    }
  }, []);

  useEffect(() => {
    refreshStatus();
    if (typeof window !== "undefined") {
      if (localStorage.getItem("mwa_lang_picked")) {
        setLanguagePickedFirstLaunch(true);
      }
      if ("serviceWorker" in navigator) {
        navigator.serviceWorker.register("/sw.js").catch(() => {});
      }
    }
  }, [refreshStatus]);

  const handleLock = useCallback(async () => {
    try {
      await apiRequest("/api/auth/lock", { method: "POST" });
      refreshStatus();
    } catch {
      // ignore
    }
  }, [refreshStatus]);

  // Automatic inactivity lock & background lock
  useEffect(() => {
    if (!status?.authenticated || status.locked) return;
    const mins = status.inactivity_lock_minutes || 5;
    const lockBg = status.lock_on_background ?? true;

    const bump = () => {
      lastActivityRef.current = Date.now();
    };
    const onVisibility = () => {
      if (lockBg && document.hidden) {
        handleLock();
      }
    };

    window.addEventListener("mousemove", bump);
    window.addEventListener("keydown", bump);
    window.addEventListener("touchstart", bump);
    document.addEventListener("visibilitychange", onVisibility);

    const timer = setInterval(() => {
      if (Date.now() - lastActivityRef.current > mins * 60 * 1000) {
        handleLock();
      }
    }, 15000);

    return () => {
      window.removeEventListener("mousemove", bump);
      window.removeEventListener("keydown", bump);
      window.removeEventListener("touchstart", bump);
      document.removeEventListener("visibilitychange", onVisibility);
      clearInterval(timer);
    };
  }, [status, handleLock]);

  const handleLanguageChange = async (lang: LanguageCode) => {
    setLanguage(lang);
    if (typeof window !== "undefined") {
      localStorage.setItem("mwa_lang_picked", lang);
    }
    if (status?.authenticated && !status.locked) {
      try {
        await apiRequest("/api/security/settings", {
          method: "PUT",
          body: JSON.stringify({ preferred_language: lang }),
        });
      } catch {
        // ignore
      }
    }
  };

  const handleLogout = async () => {
    try {
      await apiRequest("/api/auth/logout", { method: "POST" });
    } catch {
      // ignore
    }
    refreshStatus();
  };

  const t = TRANSLATIONS[language];

  if (!status) {
    return (
      <div className="min-h-screen flex items-center justify-center font-term text-sm text-[#00ff9d]">
        INITIALIZING MY WEALTH AI SECURE VAULT...
      </div>
    );
  }

  // First Launch Language Selector
  if (!languagePickedFirstLaunch && !status.authenticated) {
    return (
      <LanguageGate
        language={language}
        onSelect={(l) => setLanguage(l)}
        onContinue={() => {
          if (typeof window !== "undefined") localStorage.setItem("mwa_lang_picked", language);
          setLanguagePickedFirstLaunch(true);
        }}
      />
    );
  }

  // Owner-only registration when no owner exists
  if (!status.owner_exists) {
    return (
      <OwnerRegistrationScreen
        language={language}
        onLanguageChange={handleLanguageChange}
        onRegistered={refreshStatus}
      />
    );
  }

  // Login screen
  if (!status.authenticated) {
    return (
      <LoginScreen
        language={language}
        onLanguageChange={handleLanguageChange}
        onLoggedIn={refreshStatus}
      />
    );
  }

  // PIN / Biometric Lock screen
  if (status.locked) {
    return (
      <PinLockScreen
        language={language}
        biometricEnabled={status.biometric_enabled}
        onUnlocked={refreshStatus}
        onLogout={handleLogout}
      />
    );
  }

  const navigate = (sec: SectionId) => {
    setActiveSection(sec);
    setMobileMenuOpen(false);
  };

  return (
    <div className="min-h-screen flex flex-col lg:flex-row pb-16 lg:pb-0">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:w-68 lg:flex-col lg:fixed lg:inset-y-0 glass-panel border-r border-[#00ff9d]/20 z-30">
        <div className="p-5 border-b border-white/10">
          <div className="font-cyber text-base text-[#00ff9d] tracking-wider">{t.appName}</div>
          <div className="text-[10px] font-term text-cyan-300/80 mt-0.5">{t.tagline}</div>
        </div>
        <nav className="flex-1 overflow-y-auto p-3 space-y-1">
          {ALL_SECTIONS.map((s) => {
            const Icon = SECTION_ICONS[s.id];
            const active = activeSection === s.id;
            return (
              <button
                key={s.id}
                type="button"
                onClick={() => navigate(s.id)}
                className={`w-full flex items-center gap-2.5 px-3 py-2 rounded-xl text-xs font-medium transition cursor-pointer ${
                  active
                    ? "bg-[#00ff9d]/15 text-[#00ff9d] border border-[#00ff9d]/40"
                    : "text-slate-300 hover:bg-white/5 hover:text-white"
                }`}
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span className="truncate">{t.nav[s.id]}</span>
              </button>
            );
          })}
        </nav>
      </aside>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="w-72 glass-panel h-full overflow-y-auto p-4 space-y-2">
            <div className="flex items-center justify-between pb-3 border-b border-white/10">
              <span className="font-cyber text-sm text-[#00ff9d]">{t.appName}</span>
              <button type="button" onClick={() => setMobileMenuOpen(false)} className="p-1 text-slate-300">
                <X className="w-5 h-5" />
              </button>
            </div>
            {ALL_SECTIONS.map((s) => {
              const Icon = SECTION_ICONS[s.id];
              return (
                <button
                  key={s.id}
                  type="button"
                  onClick={() => navigate(s.id)}
                  className={`w-full flex items-center gap-2.5 px-3 py-2.5 rounded-xl text-xs ${
                    activeSection === s.id ? "bg-[#00ff9d]/15 text-[#00ff9d]" : "text-slate-300"
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span>{t.nav[s.id]}</span>
                </button>
              );
            })}
          </div>
          <div className="flex-1 bg-black/60" onClick={() => setMobileMenuOpen(false)} />
        </div>
      )}

      {/* Main Command Workspace */}
      <div className="flex-1 lg:pl-68 flex flex-col min-w-0">
        {/* Top Telemetry Bar */}
        <header className="sticky top-0 z-20 glass-panel border-b border-white/10 px-4 py-3 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              className="lg:hidden p-2 rounded-lg bg-white/5 text-[#00ff9d]"
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <div className="truncate">
              <h1 className="text-sm sm:text-base font-bold text-white truncate">{t.nav[activeSection]}</h1>
              <div className="text-[10px] font-term text-emerald-300/80 hidden sm:block">
                OWNER VAULT: {status.owner_name} • ENCRYPTED SESSION
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            <select
              aria-label="Switch Language"
              value={language}
              onChange={(e) => handleLanguageChange(e.target.value as LanguageCode)}
              className="bg-black/60 border border-cyan-500/35 rounded-lg px-2 py-1.5 text-xs text-cyan-200"
            >
              <option value="hi">हिंदी</option>
              <option value="mr">मराठी</option>
              <option value="en">EN</option>
            </select>
            <button
              type="button"
              onClick={handleLock}
              className="px-2.5 py-1.5 rounded-lg bg-amber-500/15 border border-amber-400/40 text-amber-200 text-xs flex items-center gap-1 cursor-pointer"
              title={t.lockNowBtn}
            >
              <Lock className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">{t.lockNowBtn}</span>
            </button>
            <button
              type="button"
              onClick={handleLogout}
              className="px-2.5 py-1.5 rounded-lg bg-rose-500/15 border border-rose-400/40 text-rose-200 text-xs flex items-center gap-1 cursor-pointer"
              title={t.logoutBtn}
            >
              <LogOut className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">{t.logoutBtn}</span>
            </button>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 max-w-7xl w-full mx-auto">
          {activeSection === "home" && (
            <HomeSection
              language={language}
              ownerName={status.owner_name || "Owner"}
              wealthSummary={wealthSummary}
              onNavigate={navigate}
              onQuickAsk={(q) => {
                setPendingAiQuestion(q);
                navigate("ai_research");
              }}
            />
          )}
          {activeSection === "my_wealth" && <MyWealthSection language={language} wealthSummary={wealthSummary} />}
          {activeSection === "profile" && <ProfileSection language={language} onSaved={refreshStatus} />}
          {activeSection === "stocks" && <StocksSection language={language} />}
          {activeSection === "mutual_funds" && <MutualFundsSection language={language} />}
          {activeSection === "sip_manager" && <SipManagerSection language={language} onChanged={refreshStatus} />}
          {activeSection === "portfolio" && <PortfolioSection language={language} onChanged={refreshStatus} />}
          {activeSection === "ai_research" && <AiResearchSection language={language} initialQuestion={pendingAiQuestion} />}
          {activeSection === "risk_protection" && <RiskProtectionSection language={language} />}
          {activeSection === "future_planner" && <FuturePlannerSection language={language} onChanged={refreshStatus} />}
          {activeSection === "market_intelligence" && <MarketIntelligenceSection language={language} />}
          {activeSection === "fraud_center" && <FraudCenterSection language={language} />}
          {activeSection === "ai_expert_room" && <AiExpertRoomSection language={language} />}
          {activeSection === "paper_trading" && <PaperTradingSection language={language} />}
          {activeSection === "education" && <EducationSection language={language} />}
          {activeSection === "reports" && <ReportsSection language={language} wealthSummary={wealthSummary} />}
          {activeSection === "notifications" && <NotificationsSection language={language} />}
          {activeSection === "security" && (
            <SecuritySettingsSection
              language={language}
              onSettingsChanged={refreshStatus}
              onDeletedVault={() => {
                setStatus(null);
                refreshStatus();
              }}
            />
          )}
          {activeSection === "language" && (
            <LanguageSettingsSection language={language} onChangeLanguage={handleLanguageChange} />
          )}
        </main>
      </div>

      {/* Mobile Bottom Quick Nav */}
      <nav className="lg:hidden fixed bottom-0 inset-x-0 glass-panel border-t border-[#00ff9d]/25 flex justify-around py-2 z-30">
        {(["home", "portfolio", "sip_manager", "ai_research", "security"] as SectionId[]).map((id) => {
          const Icon = SECTION_ICONS[id];
          const active = activeSection === id;
          return (
            <button
              key={id}
              type="button"
              onClick={() => navigate(id)}
              className={`flex flex-col items-center gap-0.5 text-[10px] ${
                active ? "text-[#00ff9d]" : "text-slate-400"
              }`}
            >
              <Icon className="w-4 h-4" />
              <span className="max-w-[64px] truncate">{t.nav[id]}</span>
            </button>
          );
        })}
      </nav>
    </div>
  );
}
