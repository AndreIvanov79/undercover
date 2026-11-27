import { endpoints, useApi } from "./api";
import { Loading, StatusChip } from "./components";
import { CustomerPanels, PolicyPanel, StoryPanels } from "./ClaimRecords";
import { Decision } from "./Decision";
import { label, money } from "./format";

export function ClaimPage({ claimId }: Readonly<{ claimId: string }>) {
  const claim = useApi(endpoints.claim(claimId));
  const policy = useApi(endpoints.policy(claimId));
  const customer = useApi(endpoints.customer(claimId));
  const outcome = useApi(endpoints.outcome(claimId));

  if (!claim.data || !policy.data || !customer.data || !outcome.data) {
    const failed = [claim, policy, customer, outcome].some((r) => r.failed);
    return <Loading failed={failed} />;
  }

  return (
    <>
      <p>
        <a href="#/">Back to the queue</a>
      </p>
      <h1>
        <span className="id">{claim.data.claim_id}</span> {claim.data.summary}
      </h1>
      <p className="subtitle">
        <StatusChip status={outcome.data.status} />
        {label(claim.data.claim_type)}, {money(claim.data.amount_claimed)}{" "}
        claimed
      </p>
      <div className="columns">
        <div>
          <StoryPanels claim={claim.data} />
        </div>
        <div>
          <Decision outcome={outcome.data} />
          <PolicyPanel policy={policy.data} />
          <CustomerPanels customer={customer.data} />
        </div>
      </div>
    </>
  );
}
