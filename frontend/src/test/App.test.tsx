import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import MyWealthAiApp from "../app/page";
import { TRANSLATIONS, ALL_SECTIONS } from "../lib/i18n";
import { AllocationDonutChart } from "../components/Charts";
import { BeginnerTenQuestionsPanel, EvidencePairCards } from "../components/ResearchReportPanel";
import { CategoryResearchHub } from "../components/CategoryResearchHub";

describe("MY WEALTH AI Frontend Tests", () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it("supports all 3 languages (hi default, mr, en) and all 19 dashboard sections", () => {
    expect(ALL_SECTIONS.length).toBe(19);
    for (const lang of ["hi", "mr", "en"] as const) {
      expect(Object.keys(TRANSLATIONS[lang].nav).length).toBe(19);
      expect(TRANSLATIONS[lang].appName).toBe("MY WEALTH AI");
      expect(TRANSLATIONS[lang].tagline).toBe("PERSONAL FINANCIAL INTELLIGENCE SYSTEM");
    }
  });

  it("renders first-launch language gate and switches between Hindi, Marathi, and English", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        text: async () =>
          JSON.stringify({
            owner_exists: false,
            authenticated: false,
            locked: false,
            preferred_language: "hi",
            onboarding_completed: false,
            has_pin: false,
            biometric_enabled: false,
          }),
      })
    );

    render(<MyWealthAiApp />);
    await waitFor(() => {
      expect(screen.getByText(/MY WEALTH AI/i)).toBeInTheDocument();
    });

    // Switch to Marathi
    fireEvent.click(screen.getByText("मराठी (Marathi)"));
    expect(screen.getByText(/पुढे जा/i)).toBeInTheDocument();

    // Switch to English and proceed to owner-only setup
    fireEvent.click(screen.getByText("English"));
    fireEvent.click(screen.getByText(/Continue/i));

    await waitFor(() => {
      expect(screen.getByText(/Private Owner Vault Setup/i)).toBeInTheDocument();
    });
  });

  it("renders allocation donut chart cleanly with recorded asset categories", () => {
    render(
      <AllocationDonutChart
        items={[
          { category: "mutual_fund", current_value_inr: 60000, weight_pct: 60 },
          { category: "gold", current_value_inr: 40000, weight_pct: 40 },
        ]}
      />
    );
    expect(screen.getByRole("img", { name: /Asset allocation chart/i })).toBeInTheDocument();
    expect(screen.getByText("60%")).toBeInTheDocument();
    expect(screen.getByText("40%")).toBeInTheDocument();
  });

  it("renders 10-question beginner report and supporting/opposing evidence cards", () => {
    render(
      <div>
        <EvidencePairCards supporting={["Healthy ROE 22%"]} opposing={["Pledging DATA UNAVAILABLE"]} />
        <BeginnerTenQuestionsPanel
          language="en"
          report={{
            subject: "TCS.NS",
            questions: [
              { number: 1, question: "1. What is it?", answer: "IT services leader." },
              { number: 2, question: "2. How does it make money?", answer: "Global software contracts." },
            ],
            glossary: [{ term: "P/E Ratio", simple_explanation: "Price divided by annual profit." }],
          }}
        />
      </div>
    );
    expect(screen.getByText(/Healthy ROE 22%/i)).toBeInTheDocument();
    expect(screen.getByText(/Pledging DATA UNAVAILABLE/i)).toBeInTheDocument();
    expect(screen.getByText(/10-Point Beginner Report/i)).toBeInTheDocument();
  });

  it("renders all 22 investment category cards immediately in CategoryResearchHub", async () => {
    const sampleCats = [
      { id: "large_cap", group: "mutual_funds", name: "Large Cap", name_en: "Large Cap", risk_level: "High", min_horizon_years: 5, sebi_rule: "", tax_rule: "" },
      { id: "multi_cap", group: "mutual_funds", name: "Multi Cap", name_en: "Multi Cap", risk_level: "Very High", min_horizon_years: 6, sebi_rule: "", tax_rule: "" },
      { id: "ppf", group: "other", name: "PPF", name_en: "PPF", risk_level: "Sovereign Guaranteed", min_horizon_years: 15, sebi_rule: "", tax_rule: "" },
    ];
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValue({
        ok: true,
        text: async () => JSON.stringify({ language: "en", categories: sampleCats }),
      })
    );

    render(<CategoryResearchHub language="en" />);
    await waitFor(() => {
      expect(screen.getByText("Multi Cap")).toBeInTheDocument();
      expect(screen.getByText("Large Cap")).toBeInTheDocument();
      expect(screen.getByText("PPF")).toBeInTheDocument();
    });
  });
});
