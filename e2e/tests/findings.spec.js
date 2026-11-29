// The Findings view: points of comparison from the AI reading, one round at a time (site/findings.js).
import { readFileSync } from "node:fs";
import { test, expect } from "./helpers.js";

const FINDINGS = JSON.parse(readFileSync(new URL("../../site/data/findings.json", import.meta.url), "utf8"));
const roundName = id => `Round ${id.replace(/^R/, "")}`;

test("findings open on the latest read round, labelled as AI reading", async ({ page }) => {
  await page.goto("/#findings");
  await expect(page.locator("#round-tabs button")).toHaveCount(FINDINGS.rounds.length);
  await expect(page.locator(`#round-tabs button[data-round="${FINDINGS.latest}"]`)).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator("#ai-label")).toContainText("published checklist");
  await expect(page.locator("#ai-label")).toContainText("not research findings");
});

test("every round can be chosen, and each shows its cards or says the reading isn't published", async ({ page }) => {
  await page.goto("/#findings");
  for (const r of FINDINGS.rounds) {
    await page.click(`#round-tabs button[data-round="${r.id}"]`);
    await expect(page.locator(`#round-tabs button[data-round="${r.id}"]`)).toHaveAttribute("aria-pressed", "true");
    await expect(page.locator("#findings-body .round-intro")).toContainText(roundName(r.id));
    if (r.cards) {
      for (const id of Object.keys(r.cards)) await expect(page.locator(`#card-${id}`)).toBeVisible();
      await expect(page.locator("#findings-body .two-ways").first()).toBeVisible();
    } else {
      await expect(page.locator("#findings-body")).toContainText("isn't published yet");
    }
    if (r.measures) await expect(page.locator("#findings-body details.method")).toContainText(roundName(r.id));
  }
});

test("the chosen round is remembered", async ({ page }) => {
  const oldest = FINDINGS.rounds[0].id;
  await page.goto("/#findings");
  await page.click(`#round-tabs button[data-round="${oldest}"]`);
  await page.reload();
  await expect(page.locator(`#round-tabs button[data-round="${oldest}"]`)).toHaveAttribute("aria-pressed", "true");
});

test("findings text never claims a model feels or ranks the models", async ({ page }) => {
  await page.goto("/#findings");
  await expect(page.locator("#findings-body .round-intro")).toBeVisible();
  const text = (await page.locator("#findings-body").innerText()).toLowerCase();
  for (const banned of [" is conscious", "feels sad", "more honest", "safer than", "better than"]) expect(text).not.toContain(banned);
});
