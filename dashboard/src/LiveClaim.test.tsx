import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
} from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { ClaimPage } from "./ClaimPage";
import { claimRoutes, held, stubBackend, waiting } from "./testing";

const paid = {
  ...held,
  status: "decided",
  sign_off: { handler_name: "Dana Whitfield", signed_at: "2026-11-27" },
  payment: { amount: 1420, paid_at: "2026-11-27" },
};

beforeEach(() => {
  vi.useFakeTimers({ shouldAdvanceTime: true });
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

async function nextRefresh() {
  await act(() => vi.advanceTimersByTimeAsync(1100));
}

it("shows new steps and the new status without a reload", async () => {
  const routes: Record<string, unknown> = claimRoutes(waiting);
  stubBackend(routes);
  render(<ClaimPage claimId="CLM-1001" />);
  expect(await screen.findByText("No steps yet")).toBeDefined();

  routes["/api/claims/CLM-1001/outcome"] = {
    ...waiting,
    status: "in_progress",
  };
  routes["/api/claims/CLM-1001/steps"] = [
    { step_id: 1, kind: "tool_call", title: "read_claim", detail: "{}" },
    { step_id: 2, kind: "tool_result", title: "read_claim", detail: "A claim" },
    { step_id: 3, kind: "reply", title: "reply", detail: "All done." },
  ];
  await nextRefresh();

  expect(screen.getByText("In progress")).toBeDefined();
  expect(screen.getByText("Read the claim")).toBeDefined();
  expect(screen.getByText("Read the claim: result")).toBeDefined();
  expect(screen.getByText("All done.")).toBeDefined();
});

it("keeps the page and warns when updates fail", async () => {
  const routes: Record<string, unknown> = claimRoutes(waiting);
  stubBackend(routes);
  render(<ClaimPage claimId="CLM-1001" />);
  await screen.findByText("No decision yet");
  delete routes["/api/claims/CLM-1001/outcome"];
  await nextRefresh();
  expect(screen.getByRole("alert").textContent).toContain("out of date");
  expect(screen.getByText("No decision yet")).toBeDefined();
});

async function chooseHandler() {
  const button = await screen.findByRole("button", {
    name: "Sign off and pay",
  });
  expect(button.hasAttribute("disabled")).toBe(true);
  await screen.findByRole("option", { name: "Dana Whitfield" });
  fireEvent.change(screen.getByRole("combobox"), {
    target: { value: "HND-01" },
  });
  return button;
}

it("signs off a held payout", async () => {
  const routes: Record<string, unknown> = {
    ...claimRoutes(held),
    "/api/claims/CLM-1001/sign-off": {},
  };
  const fetch = stubBackend(routes);
  render(<ClaimPage claimId="CLM-1001" />);
  const button = await chooseHandler();
  routes["/api/claims/CLM-1001/outcome"] = paid;
  fireEvent.click(button);

  expect(await screen.findByText("$1,420.00 paid")).toBeDefined();
  expect(screen.getByText("Dana Whitfield")).toBeDefined();
  expect(screen.queryByRole("button")).toBeNull();
  expect(fetch).toHaveBeenCalledWith(
    "/api/claims/CLM-1001/sign-off",
    expect.objectContaining({ body: '{"handler_id":"HND-01"}' }),
  );
});

it.each([
  [
    () =>
      Promise.resolve(
        Response.json({ detail: "Already paid." }, { status: 409 }),
      ),
    "Already paid.",
  ],
  [() => Promise.reject(new Error("offline")), "Could not reach the backend."],
])("says why a sign-off failed", async (answer, message) => {
  const answerRoutes = stubBackend(claimRoutes(held));
  vi.stubGlobal("fetch", (path: string) =>
    path.endsWith("/sign-off") ? answer() : answerRoutes(path),
  );
  render(<ClaimPage claimId="CLM-1001" />);
  fireEvent.click(await chooseHandler());
  expect(await screen.findByRole("alert")).toHaveProperty(
    "textContent",
    message,
  );
});
