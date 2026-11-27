import type { Step } from "./api";
import { Panel } from "./components";
import { label } from "./format";

const ACTIONS: Record<string, string> = {
  read_claim: "Read the claim",
  read_policy: "Read the policy",
  read_claim_history: "Read the claim history",
  read_policy_wording: "Read the policy wording",
  record_decision: "Record the decision",
  pay_claim: "Pay the claim",
};

function StepEntry({ step }: Readonly<{ step: Step }>) {
  if (step.kind === "reply") {
    return (
      <>
        <strong>Reply</strong>
        <p>{step.detail}</p>
      </>
    );
  }
  const action = ACTIONS[step.title] ?? label(step.title);
  const name = step.kind === "tool_call" ? action : `${action}: result`;
  if (step.detail === "{}") return <strong>{name}</strong>;
  return (
    <details>
      <summary>{name}</summary>
      <pre>{step.detail}</pre>
    </details>
  );
}

export function Steps({ steps }: Readonly<{ steps: Step[] }>) {
  return (
    <Panel title="Agent steps">
      {steps.length === 0 ? (
        <p>No steps yet</p>
      ) : (
        <ol className="steps">
          {steps.map((step) => (
            <li key={step.step_id}>
              <StepEntry step={step} />
            </li>
          ))}
        </ol>
      )}
    </Panel>
  );
}
