import { useState, type SyntheticEvent } from "react";
import { endpoints, signOff, useApi } from "./api";
import { Panel } from "./components";
import { money } from "./format";

interface Props {
  claimId: string;
  payout: number;
  onSigned: () => Promise<void>;
}

export function SignOff({ claimId, payout, onSigned }: Readonly<Props>) {
  const { data: handlers, failed } = useApi(endpoints.handlers);
  const [handlerId, setHandlerId] = useState("");
  const [sending, setSending] = useState(false);
  const [problem, setProblem] = useState("");

  async function submit(event: SyntheticEvent) {
    event.preventDefault();
    setSending(true);
    setProblem("");
    try {
      setProblem((await signOff(claimId, handlerId)) ?? "");
      await onSigned();
    } catch {
      setProblem("Could not reach the backend.");
    } finally {
      setSending(false);
    }
  }

  return (
    <Panel title="Sign-off">
      <p>
        A payout of <strong className="id">{money(payout)}</strong> is over the
        approval limit.
      </p>
      <form onSubmit={(event) => void submit(event)}>
        <label>
          Handler
          <select
            value={handlerId}
            onChange={(event) => {
              setHandlerId(event.target.value);
            }}
          >
            <option value="">Choose a handler</option>
            {handlers
              ?.filter((handler) => handler.can_approve_over_limit)
              .map((handler) => (
                <option key={handler.handler_id} value={handler.handler_id}>
                  {handler.name}
                </option>
              ))}
          </select>
        </label>
        <button type="submit" disabled={!handlerId || sending}>
          Sign off and pay
        </button>
      </form>
      {(problem || failed) && (
        <p role="alert">{problem || "Could not load the handlers."}</p>
      )}
    </Panel>
  );
}
