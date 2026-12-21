import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { StatusBadge } from "../components/StatusBadge";
import { LandingPage } from "../pages/LandingPage";
import { LoginPage } from "../pages/AuthPages";
import { AuthProvider } from "../context/AuthContext";

describe("AgentFlow AI Frontend", () => {
  it("renders landing page with entry points", () => {
    render(
      <MemoryRouter>
        <LandingPage />
      </MemoryRouter>
    );
    expect(screen.getByText("Enterprise Multi-Agent AI Orchestration")).toBeInTheDocument();
    expect(screen.getByText("Launch Console")).toBeInTheDocument();
  });

  it("renders login form with accessible labels", () => {
    render(
      <QueryClientProvider client={new QueryClient()}><AuthProvider>
        <MemoryRouter>
          <LoginPage />
        </MemoryRouter>
      </AuthProvider></QueryClientProvider>
    );
    expect(screen.getByLabelText("Email")).toBeInTheDocument();
    expect(screen.getByLabelText("Password")).toBeInTheDocument();
  });

  it("renders all workflow status badges", () => {
    const statuses = ["QUEUED", "RUNNING", "AWAITING_REVIEW", "COMPLETED", "REJECTED", "FAILED"] as const;
    statuses.forEach((s) => {
      const { unmount } = render(<StatusBadge status={s} />);
      expect(screen.getByText(s)).toBeInTheDocument();
      unmount();
    });
  });
});
