import { useCallback, useEffect, useState } from "react";

export type Status =
  "waiting" | "in_progress" | "awaiting_sign_off" | "decided";

export interface ClaimSummary {
  claim_id: string;
  customer_name: string;
  claim_type: string;
  summary: string;
  submitted_on: string;
  amount_claimed: number;
  status: Status;
  decision: string | null;
  payout: number | null;
}

export interface Claim {
  claim_id: string;
  claim_type: string;
  submitted_on: string;
  incident_date: string;
  incident_location: string;
  summary: string;
  story: string;
  amount_claimed: number;
  items: { description: string; category: string; amount: number }[];
  documents: { name: string; type: string; content: string }[];
}

export interface Policy {
  policy_id: string;
  plan: string;
  add_ons: string[];
  purchased_on: string;
  sold_through: string;
  status: string;
  travelers: string[];
  trip: {
    destination: string;
    departs_on: string;
    returns_on: string;
    trip_cost: number;
  };
}

export interface Customer {
  name: string;
  email: string;
  phone: string;
  customer_since: string;
  previous_claims: {
    claim_id: string;
    incident_date: string;
    summary: string;
    outcome: string;
    amount_paid: number;
  }[];
}

export interface Outcome {
  status: Status;
  decision: {
    decision: string;
    payout: number;
    reason: string;
    policy_section: string;
  } | null;
  sign_off: { handler_name: string; signed_at: string } | null;
  payment: { amount: number; paid_at: string } | null;
}

/** An API path that carries the type of what it returns. */
export type Endpoint<T> = string & { readonly returns?: T };

const claimPath = (claimId: string, part: string) =>
  `/api/claims/${claimId}${part}`;

export const endpoints = {
  claims: "/api/claims" as Endpoint<ClaimSummary[]>,
  claim: (id: string) => claimPath(id, "") as Endpoint<Claim>,
  policy: (id: string) => claimPath(id, "/policy") as Endpoint<Policy>,
  customer: (id: string) => claimPath(id, "/customer") as Endpoint<Customer>,
  outcome: (id: string) => claimPath(id, "/outcome") as Endpoint<Outcome>,
  steps: (id: string) => claimPath(id, "/steps") as Endpoint<Step[]>,
  handlers: "/api/handlers" as Endpoint<Handler[]>,
  instructions: "/api/instructions" as Endpoint<{ instructions: string }>,
};

export interface Step {
  step_id: number;
  kind: "tool_call" | "tool_result" | "reply";
  title: string;
  detail: string;
}

export interface Handler {
  handler_id: string;
  name: string;
  can_approve_over_limit: boolean;
}

/** Sign off a held payout. Returns the backend's reason if it refuses. */
export async function signOff(claimId: string, handlerId: string) {
  const response = await fetch(claimPath(claimId, "/sign-off"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ handler_id: handlerId }),
  });
  if (response.ok) return null;
  const { detail } = (await response.json()) as { detail: string };
  return detail;
}

async function get(path: string): Promise<unknown> {
  const response = await fetch(path);
  if (!response.ok) throw new Error(`${path}: ${String(response.status)}`);
  return response.json();
}

/** Load an endpoint, and load it again every so many milliseconds if asked. */
export function useApi<T>(path: Endpoint<T>, every?: number) {
  const [data, setData] = useState<T>();
  const [failed, setFailed] = useState(false);

  const load = useCallback(
    () =>
      get(path).then(
        (result) => {
          setData(result as T);
          setFailed(false);
        },
        () => {
          setFailed(true);
        },
      ),
    [path],
  );

  useEffect(() => {
    let timer: number | undefined;
    let stopped = false;
    async function poll() {
      await load();
      if (every && !stopped) {
        timer = window.setTimeout(() => void poll(), every);
      }
    }
    void poll();
    return () => {
      stopped = true;
      window.clearTimeout(timer);
    };
  }, [load, every]);

  return { data, failed, reload: load };
}

export const REFRESH_MS = 1000;
