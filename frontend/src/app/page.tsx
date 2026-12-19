"use client";

import React, { useState, useCallback } from "react";
import { Navbar, ExperienceMode } from "@/components/Navbar";
import { LandingExperience } from "@/components/LandingExperience";
import { VisitorExperience } from "@/components/VisitorExperience";
import { BusinessCopilot } from "@/components/BusinessCopilot";
import { CommandCenter } from "@/components/CommandCenter";
import { NexusAgentDrawer } from "@/components/NexusAgentDrawer";
import { VideoShowcaseModal } from "@/components/VideoShowcaseModal";
import { AboutDataModal } from "@/components/AboutDataModal";
import { GuidedTour } from "@/components/GuidedTour";

export default function HomePage() {
  const [mode, setMode] = useState<ExperienceMode>("overview");
  const [agentOpen, setAgentOpen] = useState(false);
  const [videoOpen, setVideoOpen] = useState(false);
  const [aboutDataOpen, setAboutDataOpen] = useState(false);
  const [tourOpen, setTourOpen] = useState(false);
  const [tourStep, setTourStep] = useState(0);

  const handleNavigate = useCallback((next: ExperienceMode) => {
    setMode(next);
    if (typeof window !== "undefined") {
      window.scrollTo({ top: 0, behavior: "smooth" });
    }
  }, []);

  const handleStartTour = useCallback(() => {
    setTourStep(0);
    setTourOpen(true);
  }, []);

  return (
    <div className="min-h-screen flex flex-col">
      <Navbar
        mode={mode}
        onModeChange={handleNavigate}
        onOpenAgent={() => setAgentOpen(true)}
        onOpenVideo={() => setVideoOpen(true)}
        onStartTour={handleStartTour}
        onOpenAboutData={() => setAboutDataOpen(true)}
      />

      <main className={`flex-1 ${tourOpen ? "pb-64 sm:pb-0" : ""}`}>
        {mode === "overview" && (
          <LandingExperience
            onNavigate={handleNavigate}
            onOpenVideo={() => setVideoOpen(true)}
            onStartTour={handleStartTour}
            onOpenAboutData={() => setAboutDataOpen(true)}
          />
        )}
        {mode === "visitor" && <VisitorExperience />}
        {mode === "business" && <BusinessCopilot />}
        {mode === "command" && <CommandCenter />}
      </main>

      <NexusAgentDrawer
        open={agentOpen}
        onClose={() => setAgentOpen(false)}
        activeRole={mode === "overview" ? "visitor" : mode}
      />

      <VideoShowcaseModal open={videoOpen} onClose={() => setVideoOpen(false)} />
      <AboutDataModal open={aboutDataOpen} onClose={() => setAboutDataOpen(false)} />

      <GuidedTour
        open={tourOpen}
        stepIndex={tourStep}
        onStepChange={setTourStep}
        onNavigate={setMode}
        onClose={() => setTourOpen(false)}
      />
    </div>
  );
}
