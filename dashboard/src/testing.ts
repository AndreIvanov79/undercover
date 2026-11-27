import { vi } from "vitest";

/** Answer fetch from a table of paths, in place of the backend. */
export function stubBackend(routes: Record<string, unknown>) {
  const fetch = vi.fn((path: string) =>
    Promise.resolve(
      path in routes
        ? Response.json(routes[path])
        : new Response("{}", { status: 404 }),
    ),
  );
  vi.stubGlobal("fetch", fetch);
  return fetch;
}

export const summary = {
  claim_id: "CLM-1001",
  customer_name: "Maya Patel",
  claim_type: "trip_delay",
  summary: "Flight home canceled",
  submitted_on: "2026-06-24",
  amount_claimed: 1420,
  status: "waiting",
  decision: null,
  payout: null,
};

const claim = {
  ...summary,
  incident_date: "2026-06-18",
  incident_location: "Rome, Italy",
  story: "My flight was canceled.",
  items: [{ description: "Hotel", category: "accommodation", amount: 245 }],
  documents: [{ name: "Hotel receipt", type: "receipt", content: "Paid." }],
};

const policy = {
  policy_id: "POL-2001",
  plan: "premium",
  add_ons: [],
  purchased_on: "2026-04-22",
  sold_through: "Meridian Air checkout",
  status: "active",
  travelers: ["Maya Patel"],
  trip: {
    destination: "Rome, Italy",
    departs_on: "2026-06-10",
    returns_on: "2026-06-18",
    trip_cost: 3100,
  },
};

const customer = {
  name: "Maya Patel",
  email: "maya.patel@example.com",
  phone: "+1 201 555 0143",
  customer_since: "2023-04-11",
  previous_claims: [
    {
      claim_id: "CLM-0412",
      incident_date: "2024-08-09",
      summary: "Bag arrived late",
      outcome: "approved",
      amount_paid: 140,
    },
  ],
};

export const waiting = {
  status: "waiting",
  decision: null,
  sign_off: null,
  payment: null,
};

export const held = {
  ...waiting,
  status: "awaiting_sign_off",
  decision: {
    decision: "approve",
    payout: 1420,
    reason: "The delay is covered.",
    policy_section: "3. Trip Delay",
  },
};

export function claimRoutes(outcome: unknown) {
  const path = "/api/claims/CLM-1001";
  return {
    [path]: claim,
    [`${path}/policy`]: policy,
    [`${path}/customer`]: customer,
    [`${path}/outcome`]: outcome,
    [`${path}/steps`]: [],
    "/api/handlers": [
      {
        handler_id: "HND-01",
        name: "Dana Whitfield",
        can_approve_over_limit: true,
      },
    ],
  };
}
