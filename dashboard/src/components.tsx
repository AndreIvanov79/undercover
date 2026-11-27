import type { ReactNode } from "react";
import type { Status } from "./api";
import { STATUS_LABELS } from "./format";

export function StatusChip({ status }: Readonly<{ status: Status }>) {
  return <span className={`chip ${status}`}>{STATUS_LABELS[status]}</span>;
}

export function Panel(props: Readonly<{ title: string; children: ReactNode }>) {
  return (
    <section className="panel">
      <h2>{props.title}</h2>
      {props.children}
    </section>
  );
}

export function Loading({ failed }: Readonly<{ failed: boolean }>) {
  return failed ? (
    <p role="alert">Could not load this from the backend.</p>
  ) : (
    <p>Loading</p>
  );
}

export function Facts({ facts }: Readonly<{ facts: [string, ReactNode][] }>) {
  return (
    <dl>
      {facts.map(([term, value]) => (
        <div key={term}>
          <dt>{term}</dt>
          <dd>{value}</dd>
        </div>
      ))}
    </dl>
  );
}
