import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { App } from "./App";
import { claimRoutes, held, stubBackend, summary, waiting } from "./testing";

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  window.location.hash = "";
});

function open(hash: string) {
  window.location.hash = hash;
  render(<App />);
}

it("lists the queue with a count for each status", async () => {
  stubBackend({
    "/api/claims": [
      summary,
      {
        ...summary,
        claim_id: "CLM-1002",
        status: "decided",
        decision: "approve",
        payout: 370,
      },
    ],
  });
  open("");
  const link = await screen.findByRole("link", { name: "CLM-1001" });
  expect(link.getAttribute("href")).toBe("#/claims/CLM-1001");
  expect(screen.getByText("$370.00")).toBeDefined();
  expect(
    screen.getAllByRole("listitem").map((item) => item.textContent),
  ).toEqual([
    "1 Waiting",
    "0 In progress",
    "0 Waiting for sign-off",
    "1 Decided",
  ]);
});

it("shows a claim in full", async () => {
  stubBackend(claimRoutes(waiting));
  open("#/claims/CLM-1001");
  expect(await screen.findByText("My flight was canceled.")).toBeDefined();
  expect(screen.getByText("Hotel receipt")).toBeDefined();
  expect(screen.getByText("POL-2001")).toBeDefined();
  expect(screen.getByText("Bag arrived late")).toBeDefined();
  expect(screen.getByText("No decision yet")).toBeDefined();
});

it("shows the decision, its reason and the held payment", async () => {
  stubBackend(claimRoutes(held));
  open("#/claims/CLM-1001");
  expect(await screen.findByText("The delay is covered.")).toBeDefined();
  expect(screen.getByText("3. Trip Delay")).toBeDefined();
  expect(screen.getByText("Held until a handler signs off")).toBeDefined();
});

it("shows the instructions with nothing to edit", async () => {
  stubBackend({ "/api/instructions": { instructions: "Work one claim." } });
  open("#/instructions");
  expect(await screen.findByText("Work one claim.")).toBeDefined();
  expect(screen.queryByRole("textbox")).toBeNull();
});

it.each(["", "#/claims/CLM-1001", "#/instructions"])(
  "says when the backend fails on %s",
  async (hash) => {
    stubBackend({});
    open(hash);
    expect(await screen.findByRole("alert")).toBeDefined();
  },
);
