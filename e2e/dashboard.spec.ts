import { expect, test } from "@playwright/test";

test("a claim opens from the queue", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "CLM-1002" }).click();
  await expect(page.getByRole("heading", { name: "Story" })).toBeVisible();
});
