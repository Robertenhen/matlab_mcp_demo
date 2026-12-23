import { expect, test } from "@playwright/test";

test("operates the full demo loop without an approval screen", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByTestId("workbench")).toBeVisible();

  await page.getByTestId("open-create-project").click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.route("**/api/dialog/directory", (route) =>
    route.fulfill({
      status: 200,
      contentType: "application/json",
      body: JSON.stringify({ path: "D:\\models\\selected-bundle" }),
    }),
  );
  await page.getByTestId("choose-directory").click();
  await expect(page.getByTestId("model-bundle-directory")).toHaveValue(
    "D:\\models\\selected-bundle",
  );
  await page.unroute("**/api/dialog/directory");
  await page.getByTestId("create-demo-project").click();
  await expect(page.getByRole("dialog")).toBeHidden();
  await expect(page.locator("header").getByText("增益控制示例")).toBeVisible();

  await page.getByTestId("inspect-revision").click();
  await expect(page.getByText("mini/Gain.Gain", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "用于修改" }).click();

  await page.getByTestId("verify-revision").click();
  await expect(page.getByText("验证通过").first()).toBeVisible({ timeout: 10_000 });
  await page.getByTestId("change-baseline").click();
  await expect(page.getByText("这是当前基线")).toBeVisible();

  await page.getByTestId("change-value").fill("5");
  await page.getByTestId("submit-change").click();
  await expect(page.getByText(/已生成候选修订/)).toBeVisible();
  await expect(page.getByText("候选修订").first()).toBeVisible();

  await page.getByTestId("verify-revision").click();
  await expect(page.getByText("验证通过").first()).toBeVisible({ timeout: 10_000 });
  await page.getByTestId("change-baseline").click();
  await expect(page.getByText("这是当前基线")).toBeVisible();

  const initialRevision = page.locator("[data-testid^='revision-']").last();
  await initialRevision.click();
  await expect(page.getByTestId("change-baseline")).toContainText("回滚到此修订");
  await page.getByTestId("change-baseline").click();
  await expect(page.getByText(/已回滚到/)).toBeVisible();

  await expect(page.getByRole("button", { name: "批准" })).toHaveCount(0);
});
