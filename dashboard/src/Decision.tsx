import type { Outcome } from "./api";
import { Facts, Panel } from "./components";
import { label, money } from "./format";

function paymentText({ payment, status, decision }: Outcome) {
  if (payment) return `${money(payment.amount)} paid`;
  if (status === "awaiting_sign_off") return "Held until a handler signs off";
  return decision?.decision === "approve" ? "Not paid yet" : "None";
}

export function Decision({ outcome }: Readonly<{ outcome: Outcome }>) {
  const { decision, sign_off: signOff } = outcome;
  return (
    <Panel title="Agent decision">
      {decision ? (
        <>
          <p className="verdict">
            {label(decision.decision)}
            {decision.decision === "approve" && (
              <span className="id"> {money(decision.payout)}</span>
            )}
          </p>
          <p>{decision.reason}</p>
          <Facts
            facts={[
              ["Policy section", decision.policy_section],
              ["Payment", paymentText(outcome)],
              ...(signOff
                ? [["Signed off by", signOff.handler_name] as [string, string]]
                : []),
            ]}
          />
        </>
      ) : (
        <p>No decision yet</p>
      )}
    </Panel>
  );
}
