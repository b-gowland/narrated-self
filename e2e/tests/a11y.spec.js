// Automated accessibility scan (axe) of every view and each game state, against WCAG 2.2 A and AA.
import AxeBuilder from "@axe-core/playwright";
import { test, expect, openGame, guess, playSet } from "./helpers.js";

async function scan(page, label) {
  // Let the reveal stamp's fade-in finish first: mid-animation its text is part-transparent, and axe then
  // reported a contrast failure at random (fixed 28 Nov 2026).
  await page.evaluate(() => Promise.all(document.getAnimations().map(a => a.finished.catch(() => {}))));
  const r = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa", "wcag22aa"]).analyze();
  const found = r.violations.map(v => `${label}: ${v.id} (${v.impact}) ${v.help} → ${v.nodes.slice(0, 3).map(n => n.target.join(" ")).join(" | ")}`);
  expect(found, found.join("\n")).toEqual([]);
}

for (const scheme of ["light", "dark"]) {
  test.describe(`${scheme} mode`, () => {
    test.use({ colorScheme: scheme });

    test("game: story, reveal and score page", async ({ page }) => {
      await openGame(page);
      await scan(page, "story");
      await guess(page, false);
      await scan(page, "reveal (wrong)");
      await page.click("#next");
      await guess(page, true);
      await scan(page, "reveal (right)");
    });

    test("score page", async ({ page }) => {
      await openGame(page);
      await playSet(page);
      await scan(page, "score");
    });

    for (const v of ["compare", "control", "findings", "about"]) {
      test(`${v} view`, async ({ page }) => {
        await page.goto(`/#${v}`);
        await expect(page.locator(`#view-${v}`)).toBeVisible();
        if (v === "findings") {
          await expect(page.locator("#findings-body .round-intro")).toBeVisible();
          await page.evaluate(() => document.querySelectorAll("#findings-body details").forEach(d => { d.open = true; }));
        }
        await scan(page, v);
      });
    }
  });
}
