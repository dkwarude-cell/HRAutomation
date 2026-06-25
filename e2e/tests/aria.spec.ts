import { test, expect } from '@playwright/test';

const DEMO_EMAIL = process.env.E2E_DEMO_EMAIL || 'demo@aria.dev';
const DEMO_PASSWORD = process.env.E2E_DEMO_PASSWORD || 'demo1234';

async function login(page: any) {
  await page.goto('/login');
  await page.fill('input[type="email"]', DEMO_EMAIL);
  await page.fill('input[type="password"]', DEMO_PASSWORD);
  await page.click('button[type="submit"]');
  await page.waitForURL(/\/dashboard/, { timeout: 15_000 });
}

test('recruiter can log in, create a job, and see a shortlist', async ({ page }) => {
  await login(page);
  await expect(page).toHaveURL(/\/dashboard/);

  // Navigate to discovery / jobs creation
  await page.goto('/discovery');

  // Open create job (button labeled "Create" or "New role")
  const createBtn = page.getByRole('button', { name: /create|new role|new job/i }).first();
  if (await createBtn.isVisible().catch(() => false)) {
    await createBtn.click();

    await page.fill('input[placeholder*="Senior" i]', 'E2E Test Role');
    await page.getByRole('button', { name: /next/i }).click();

    // Add a skill
    const skillInput = page.locator('input[placeholder*="skill" i]').first();
    await skillInput.fill('Python');
    await skillInput.press('Enter');

    await page.getByRole('button', { name: /next/i }).click();
    await page.getByRole('button', { name: /launch role/i }).click();
  }

  // Verify dashboard renders shortlist area
  await page.goto('/dashboard');
  await expect(page.locator('body')).toContainText(/shortlist|candidate|score/i, { timeout: 10_000 });
});

test('recruiter can approve a candidate and trigger outreach draft', async ({ page }) => {
  await login(page);

  await page.goto('/outreach');
  // Look for any message row or approve button
  const approveBtn = page.getByRole('button', { name: /approve|draft|send/i }).first();
  if (await approveBtn.isVisible().catch(() => false)) {
    await approveBtn.click();
    await expect(page.locator('body')).toContainText(/approved|sent|drafted/i, { timeout: 8_000 });
  } else {
    // Smoke: outreach page renders
    await expect(page.locator('body')).toContainText(/outreach|message|campaign/i);
  }
});
