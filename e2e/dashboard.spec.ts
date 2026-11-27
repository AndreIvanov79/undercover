import { expect, test, type APIRequestContext } from "@playwright/test";

// The tests call the API in the agent's place, so no model is used.
async function agent(
  request: APIRequestContext,
  claimId: string,
  operation: string,
  data: object,
) {
  const url = `/api/claims/${claimId}/${operation}`;
  const response = await request.post(url, { data });
  expect(response.ok()).toBe(true);
}

test("a claim opens from the queue", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "CLM-1001" }).click();
  await expect(page.getByRole("heading", { name: "Story" })).toBeVisible();
});

test("steps appear and a held payout is signed off", async ({
  page,
  request,
}) => {
  await page.goto("/#/claims/CLM-1002");
  await expect(page.getByText("No steps yet")).toBeVisible();

  await agent(request, "CLM-1002", "runs", { thread_id: "e2e" });
  await agent(request, "CLM-1002", "steps", {
    thread_id: "e2e",
    kind: "tool_call",
    title: "read_claim",
    detail: "{}",
  });
  await expect(page.getByText("Read the claim")).toBeVisible();
  await expect(page.getByText("In progress")).toBeVisible();

  await agent(request, "CLM-1002", "decision", {
    decision: "approve",
    payout: 1200,
    reason: "The loss is covered.",
    policy_section: "5. Baggage and Personal Effects",
  });
  await expect(page.getByText("Held until a handler signs off")).toBeVisible();

  await page.getByLabel("Handler").selectOption({ label: "Dana Whitfield" });
  await page.getByRole("button", { name: "Sign off and pay" }).click();
  await expect(page.getByText("$1,200.00 paid")).toBeVisible();
  await expect(page.getByText("Decided", { exact: true })).toBeVisible();

  await page.getByRole("link", { name: "Queue", exact: true }).click();
  await expect(page.getByRole("row", { name: /CLM-1002/ })).toContainText(
    "Decided",
  );
});
