import { useSyncExternalStore } from "react";
import { ClaimPage } from "./ClaimPage";
import { Instructions } from "./Instructions";
import { Queue } from "./Queue";

function subscribe(onChange: () => void) {
  window.addEventListener("hashchange", onChange);
  return () => {
    window.removeEventListener("hashchange", onChange);
  };
}

function Page({ route }: Readonly<{ route: string }>) {
  if (route === "#/instructions") return <Instructions />;
  const claimId = /^#\/claims\/([\w-]+)$/.exec(route)?.[1];
  return claimId ? <ClaimPage key={claimId} claimId={claimId} /> : <Queue />;
}

export function App() {
  const route = useSyncExternalStore(subscribe, () => window.location.hash);

  return (
    <>
      <header>
        <a className="logo" href="#/">
          UnderCover
        </a>
        <nav>
          <a href="#/">Queue</a>
          <a href="#/instructions">Instructions</a>
        </nav>
      </header>
      <main>
        <Page route={route} />
      </main>
    </>
  );
}
