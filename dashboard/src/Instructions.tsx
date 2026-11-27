import { endpoints, useApi } from "./api";
import { Loading, Panel } from "./components";

export function Instructions() {
  const { data, failed } = useApi(endpoints.instructions);
  if (!data) return <Loading failed={failed} />;

  return (
    <>
      <h1>Agent instructions</h1>
      <Panel title="Read only">
        <pre className="instructions">{data.instructions}</pre>
      </Panel>
    </>
  );
}
