import { endpoints, REFRESH_MS, useApi, type Status } from "./api";
import { Loading, Stale, StatusChip } from "./components";
import { label, money, STATUS_LABELS } from "./format";

export function Queue() {
  const { data: claims, failed } = useApi(endpoints.claims, REFRESH_MS);
  if (!claims) return <Loading failed={failed} />;

  return (
    <>
      <h1>Claims queue</h1>
      <Stale failed={failed} />
      <ul className="counts">
        {(Object.keys(STATUS_LABELS) as Status[]).map((status) => (
          <li key={status} className={`count ${status}`}>
            <strong>
              {claims.filter((claim) => claim.status === status).length}
            </strong>{" "}
            {STATUS_LABELS[status]}
          </li>
        ))}
      </ul>
      <div className="panel scroll">
        <table>
          <thead>
            <tr>
              <th>Claim</th>
              <th>Summary</th>
              <th className="wide">Type</th>
              <th className="wide number">Claimed</th>
              <th>Status</th>
              <th>Decision</th>
              <th className="number">Payout</th>
            </tr>
          </thead>
          <tbody>
            {claims.map((claim) => (
              <tr key={claim.claim_id}>
                <td>
                  <a className="id" href={`#/claims/${claim.claim_id}`}>
                    {claim.claim_id}
                  </a>
                </td>
                <td>
                  {claim.summary}
                  <small>{claim.customer_name}</small>
                </td>
                <td className="wide">{label(claim.claim_type)}</td>
                <td className="wide number">{money(claim.amount_claimed)}</td>
                <td>
                  <StatusChip status={claim.status} />
                </td>
                <td>{claim.decision && label(claim.decision)}</td>
                <td className="number">
                  {claim.payout === null ? "" : money(claim.payout)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}
