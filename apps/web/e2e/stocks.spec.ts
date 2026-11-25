// Stocks list pagination: 20 a page over the whole sorted list, the page kept in the URL (so Back
// from a stock returns to it), and a new search starting again at page 1.
import { expect, test } from '@playwright/test';
import { choices, newEmail, progress, register, t } from './helpers.ts';

// Figures sit in left-to-right isolates (U+2066 ... U+2069) so they stay in order inside Urdu
const status = (from: number, to: number) =>
  new RegExp(`^\\u2066?${from}\\u2069?-\\u2066?${to}\\u2069? of \\d+$`, 'u');

test('the stock list pages through the catalog and keeps the page on Back', async ({ page }) => {
  test.setTimeout(90_000);
  await register(page, 'en', newEmail());
  const total = Number(await progress(page).getAttribute('aria-valuemax'));
  for (let step = 1; step <= total; step += 1) await choices(page).first().click();
  await page.getByRole('button', { name: t('en', 'onboarding.result.cta') }).click();
  await expect(page).toHaveURL(/\/dashboard$/);

  await page.goto('/stocks');
  const rows = page.locator('table tbody tr');
  const pages = page.getByRole('navigation', { name: t('en', 'common.pagination.label') });
  // The first request of a fresh test server loads the MOCK forecast model
  await expect(rows).toHaveCount(20, { timeout: 30_000 });
  await expect(pages.getByText(status(1, 20))).toBeVisible();
  await expect(
    pages.getByRole('button', { name: t('en', 'common.pagination.previous') }),
  ).toBeDisabled();
  const firstOnPageOne = await rows.first().locator('span[dir="ltr"]').first().textContent();

  // Next page: different rows, the page in the URL
  await pages.getByRole('button', { name: t('en', 'common.pagination.next') }).click();
  await expect(page).toHaveURL(/\/stocks\?page=2$/);
  await expect(pages.getByText(status(21, 40))).toBeVisible();
  await expect(pages.getByRole('button', { name: 'Page 2' })).toHaveAttribute(
    'aria-current',
    'page',
  );
  const firstOnPageTwo = await rows.first().locator('span[dir="ltr"]').first().textContent();
  expect(firstOnPageTwo).not.toBe(firstOnPageOne);

  // Into a stock and back: still page 2
  await rows.first().getByRole('link').click();
  await expect(page).toHaveURL(/\/stocks\/[A-Z0-9]+$/);
  await page.goBack();
  await expect(page).toHaveURL(/\/stocks\?page=2$/);
  await expect(rows.first().locator('span[dir="ltr"]').first()).toHaveText(firstOnPageTwo ?? '');

  // A search starts again at page 1 and fits on one page (no page controls)
  await page.getByLabel(t('en', 'stocks.searchLabel')).fill('bank');
  await expect(page).toHaveURL(/\/stocks$/);
  await expect(pages).toBeHidden();
  await expect(rows.first()).toBeVisible();
});
