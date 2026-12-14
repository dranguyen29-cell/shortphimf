const ADMIN_USERNAME = process.env.ADMIN_USERNAME || 'superadmin';
const ADMIN_PASSWORD = process.env.ADMIN_PASSWORD || '@Admin@123@';
const USER_SITE_URL = process.env.USER_SITE_URL || 'https://www.vipshort.org';

/**
 * Đảm bảo phiên đăng nhập Admin hợp lệ trước khi chạy test.
 * Nếu trang bị chuyển về /login sẽ tự động điền tài khoản và đăng nhập.
 */
async function ensureAdminLoggedIn(page, targetPath = '/dashboard') {
  await page.goto(targetPath, { waitUntil: 'networkidle' });

  const isLoginPage =
    page.url().includes('/login') ||
    (await page.locator('input[type="password"]').isVisible().catch(() => false));

  if (isLoginPage) {
    const userInput = page
      .locator('input[name="username"], input[name="email"], input[type="text"], input[type="email"]')
      .first();
    const passInput = page.locator('input[type="password"]').first();
    const submitBtn = page.locator('button[type="submit"], button:has-text("Đăng nhập")').first();

    await userInput.fill(ADMIN_USERNAME);
    await passInput.fill(ADMIN_PASSWORD);
    await Promise.all([
      page.waitForURL((url) => !url.pathname.includes('/login'), { timeout: 15_000 }),
      submitBtn.click(),
    ]);

    if (!page.url().includes(targetPath)) {
      await page.goto(targetPath, { waitUntil: 'networkidle' });
    }
  }
}

/**
 * Gắn listener thu thập lỗi Console & API HTTP >= 400.
 */
function attachErrorCollectors(page) {
  const consoleErrors = [];
  const apiErrors = [];

  page.on('console', (msg) => {
    if (msg.type() === 'error') {
      consoleErrors.push(msg.text());
    }
  });

  page.on('pageerror', (err) => {
    consoleErrors.push(`PageError: ${err.message}`);
  });

  page.on('response', (res) => {
    if (res.url().includes('/api/') && res.status() >= 400) {
      apiErrors.push({
        status: res.status(),
        url: res.url(),
      });
    }
  });

  return { consoleErrors, apiErrors };
}

/**
 * Parse số lượt xem dạng "342K", "4.8M", "52", "1,200" về số nguyên.
 */
function parseCompactNumber(text) {
  const cleaned = String(text || '')
    .replace(/,/g, '')
    .trim()
    .toUpperCase();
  const match = cleaned.match(/([\d.]+)\s*([KM])?/);
  if (!match) return 0;
  const num = parseFloat(match[1]);
  const unit = match[2];
  if (unit === 'M') return Math.round(num * 1_000_000);
  if (unit === 'K') return Math.round(num * 1_000);
  return Math.round(num);
}

module.exports = {
  ADMIN_USERNAME,
  ADMIN_PASSWORD,
  USER_SITE_URL,
  ensureAdminLoggedIn,
  attachErrorCollectors,
  parseCompactNumber,
};
