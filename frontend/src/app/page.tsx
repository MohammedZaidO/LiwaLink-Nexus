"use client";

import React, { useState } from "react";
import { Navbar, ExperienceMode } from "@/components/Navbar";
import { VisitorExperience } from "@/components/VisitorExperience";
import { BusinessCopilot } from "@/components/BusinessCopilot";
import { CommandCenter } from "@/components/CommandCenter";
import { NexusAgentDrawer } from "@/components/NexusAgentDrawer";

export default function HomePage() {
  const [mode, setMode] = useState<ExperienceMode>("visitor");
  const [agentOpen, setAgentOpen] = useState(false);

  return (
    <div className="min-h-screen flex flex-col">
      <Navbar
        mode={mode}
        onModeChange={setMode}
        onOpenAgent={() => setAgentOpen(true)}
      />

      <main className="flex-1">
        {mode === "visitor" && <VisitorExperience />}
        {mode === "business" && <BusinessCopilot />}
        {mode === "command" && <CommandCenter />}
      </main>

      <NexusAgentDrawer
        open={agentOpen}
        onClose={() => setAgentOpen(false)}
        activeRole={mode}
      />
    </div>
  );
}
