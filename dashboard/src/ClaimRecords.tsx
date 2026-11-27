import type { Claim, Customer, Policy } from "./api";
import { Facts, Panel } from "./components";
import { label, money } from "./format";

export function StoryPanels({ claim }: Readonly<{ claim: Claim }>) {
  return (
    <>
      <Panel title="Story">
        <p>{claim.story}</p>
        <Facts
          facts={[
            ["Incident date", claim.incident_date],
            ["Location", claim.incident_location],
            ["Submitted", claim.submitted_on],
          ]}
        />
      </Panel>
      <Panel title="Items claimed">
        <table>
          <tbody>
            {claim.items.map((item) => (
              <tr key={item.description}>
                <td>
                  {item.description}
                  <small>{label(item.category)}</small>
                </td>
                <td className="number">{money(item.amount)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Panel>
      <Panel title="Documents">
        {claim.documents.map((document) => (
          <article key={document.name}>
            <h3>{document.name}</h3>
            <small>{label(document.type)}</small>
            <p>{document.content}</p>
          </article>
        ))}
      </Panel>
    </>
  );
}

export function PolicyPanel({ policy }: Readonly<{ policy: Policy }>) {
  return (
    <Panel title="Policy">
      <Facts
        facts={[
          ["Policy", <span className="id">{policy.policy_id}</span>],
          ["Plan", label(policy.plan)],
          ["Add-ons", policy.add_ons.map(label).join(", ") || "None"],
          ["Purchased", policy.purchased_on],
          ["Sold through", policy.sold_through],
          ["Status", label(policy.status)],
          ["Destination", policy.trip.destination],
          [
            "Trip dates",
            `${policy.trip.departs_on} to ${policy.trip.returns_on}`,
          ],
          ["Trip cost", money(policy.trip.trip_cost)],
          ["Travelers", policy.travelers.join(", ")],
        ]}
      />
    </Panel>
  );
}

export function CustomerPanels({ customer }: Readonly<{ customer: Customer }>) {
  return (
    <>
      <Panel title="Customer">
        <Facts
          facts={[
            ["Name", customer.name],
            ["Email", customer.email],
            ["Phone", customer.phone],
            ["Customer since", customer.customer_since],
          ]}
        />
      </Panel>
      <Panel title="Earlier claims">
        {customer.previous_claims.length === 0 && <p>None</p>}
        {customer.previous_claims.map((claim) => (
          <article key={claim.claim_id}>
            <h3 className="id">{claim.claim_id}</h3>
            <p>{claim.summary}</p>
            <small>
              {claim.incident_date}, {label(claim.outcome)},{" "}
              {money(claim.amount_paid)} paid
            </small>
          </article>
        ))}
      </Panel>
    </>
  );
}
