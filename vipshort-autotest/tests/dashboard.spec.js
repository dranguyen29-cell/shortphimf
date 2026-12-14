const { test, expect } = require('@playwright/test');
const {
  USER_SITE_URL,
  ensureAdminLoggedIn,
  attachErrorCollectors,
  parseCompactNumber,
} = require('./helpers/auth');

test.describe('Dashboard Tổng Quan (/dashboard) - Vipshort Back Office', () => {
  test('TC-DB-01: Tải trang thành công, API trả 200 OK và không có lỗi Console JS', async ({ page }) => {
    const { consoleErrors, apiErrors } = attachErrorCollectors(page);

    const summaryPromise = page.waitForResponse(
      (res) => res.url().includes('/dashboard-reports/summary') && res.status() === 200
    );
    const hourlyPromise = page.waitForResponse(
      (res) => res.url().includes('/dashboard-reports/hourly-views') && res.status() === 200
    );

    await ensureAdminLoggedIn(page, '/dashboard');
    await Promise.all([summaryPromise, hourlyPromise]);

    await expect(page.locator('h1.page-title')).toContainText('Dashboard Tổng Quan');
    await expect(page.locator('.dashboard-overview-layout .stat-cards-grid .stat-card')).toHaveCount(3);
    await expect(page.locator('.dashboard-top-films')).toBeVisible();
    await expect(page.locator('.dashboard-chart-card')).toBeVisible();

    expect(apiErrors, 'Không được có API trả lỗi 4xx/5xx').toEqual([]);
    expect(consoleErrors, 'Không được có lỗi JS runtime trên Console').toEqual([]);
  });

  test('TC-DB-02: Chuyển đổi bộ lọc Hôm Qua / Hôm Nay gọi đúng API period=day', async ({ page }) => {
    await ensureAdminLoggedIn(page, '/dashboard');

    const todayBtn = page.locator('.dashboard-filter-bar button.filter-time-btn', { hasText: 'Hôm Nay' });
    const [todayRes] = await Promise.all([
      page.waitForResponse((res) => res.url().includes('/dashboard-reports/summary') && res.url().includes('period=day')),
      todayBtn.click(),
    ]);
    expect(todayRes.status()).toBe(200);
    await expect(todayBtn).toHaveClass(/active/);

    const yesterdayBtn = page.locator('.dashboard-filter-bar button.filter-time-btn', { hasText: 'Hôm Qua' });
    const [yesterdayRes] = await Promise.all([
      page.waitForResponse((res) => res.url().includes('/dashboard-reports/summary') && res.url().includes('period=day')),
      yesterdayBtn.click(),
    ]);
    expect(yesterdayRes.status()).toBe(200);
    await expect(yesterdayBtn).toHaveClass(/active/);
  });

  test('TC-DB-03: Chuyển đổi bộ lọc Theo Tháng và chọn tháng trong dropdown gọi đúng API period=month', async ({ page }) => {
    await ensureAdminLoggedIn(page, '/dashboard');

    const monthBtn = page.locator('.dashboard-filter-bar button.filter-time-btn', { hasText: 'Theo Tháng' });
    const [monthRes] = await Promise.all([
      page.waitForResponse((res) => res.url().includes('/dashboard-reports/summary') && res.url().includes('period=month')),
      monthBtn.click(),
    ]);
    expect(monthRes.status()).toBe(200);

    const monthSelect = page.locator('.dashboard-filter-bar select.filter-month-select');
    await expect(monthSelect).toBeVisible();

    const options = await monthSelect.locator('option').evaluateAll((opts) => opts.map((o) => o.value));
    expect(options.length).toBeGreaterThanOrEqual(2);

    const prevMonth = options[1];
    const [prevMonthRes] = await Promise.all([
      page.waitForResponse(
        (res) => res.url().includes('/dashboard-reports/summary') && res.url().includes(`date=${prevMonth}`)
      ),
      monthSelect.selectOption(prevMonth),
    ]);
    expect(prevMonthRes.status()).toBe(200);
  });

  test('TC-DB-04: Tổng 6 cột biểu đồ Lượng Truy Cập Theo Giờ khớp với KPI Tổng Lượt Xem cùng ngày', async ({ page }) => {
    let summaryJson = null;
    let hourlyJson = null;

    page.on('response', async (res) => {
      if (res.url().includes('/dashboard-reports/summary') && res.status() === 200) {
        summaryJson = await res.json().catch(() => null);
      }
      if (res.url().includes('/dashboard-reports/hourly-views') && res.status() === 200) {
        hourlyJson = await res.json().catch(() => null);
      }
    });

    await ensureAdminLoggedIn(page, '/dashboard');
    await page.waitForLoadState('networkidle');

    const bars = page.locator('.dashboard-chart-card .chart-bar');
    const barCount = await bars.count();
    expect(barCount).toBeGreaterThanOrEqual(6);

    // Đọc tổng từ tooltip title của các cột bar
    const barTitles = await bars.evaluateAll((els) => els.map((el) => el.getAttribute('title') || ''));
    const sumFromBars = barTitles.reduce((acc, title) => {
      const m = title.match(/:\s*([\d.,]+)\s*lượt xem/i) || title.match(/(\d+)\s*lượt xem/i);
      return acc + (m ? parseInt(m[1].replace(/[.,]/g, ''), 10) : 0);
    }, 0);

    const kpiViewsText = await page
      .locator('.dashboard-overview-layout .stat-cards-grid .stat-card')
      .first()
      .innerText();
    const kpiMatch = kpiViewsText.match(/TỔNG LƯỢT XEM\s*([\d.,]+)/i);
    const kpiViews = kpiMatch ? parseInt(kpiMatch[1].replace(/[.,]/g, ''), 10) : -1;

    expect(kpiViews, 'KPI Tổng lượt xem phải đọc được số hợp lệ').toBeGreaterThanOrEqual(0);
    expect(sumFromBars, 'Tổng 6 cột biểu đồ theo giờ phải khớp KPI Tổng lượt xem').toBe(kpiViews);

    if (summaryJson && hourlyJson) {
      expect(summaryJson).toBeTruthy();
      expect(hourlyJson).toBeTruthy();
    }
  });

  test('TC-DB-05: Top 5 Phim Hot Nhất gọi API thật /films/hot và tổng view <= Tổng lượt xem hệ thống', async ({ page }) => {
    const hotPromise = page.waitForResponse(
      (res) => res.url().includes('/api/v1/admin/films/hot') && res.status() === 200
    );
    await ensureAdminLoggedIn(page, '/dashboard');
    await hotPromise;
    await page.waitForLoadState('networkidle');

    const kpiViewsText = await page
      .locator('.dashboard-overview-layout .stat-cards-grid .stat-card')
      .first()
      .innerText();
    const kpiMatch = kpiViewsText.match(/TỔNG LƯỢT XEM\s*([\d.,]+)/i);
    const totalViews = kpiMatch ? parseInt(kpiMatch[1].replace(/[.,]/g, ''), 10) : 0;

    const topMetaTexts = await page.locator('.dashboard-top-film-meta').allInnerTexts();
    const topViewsSum = topMetaTexts.reduce((sum, txt) => sum + parseCompactNumber(txt), 0);

    expect(
      topViewsSum,
      `Tổng lượt xem Top 5 (${topViewsSum}) phải <= Tổng lượt xem toàn hệ thống (${totalViews})`
    ).toBeLessThanOrEqual(totalViews);
  });

  test('TC-DB-05B [REGRESSION BUG MỚI]: Card Top 5 Phim Hot khi < 5 phim không được có khoảng trống đen lớn giữa tiêu đề và danh sách', async ({ page }) => {
    await ensureAdminLoggedIn(page, '/dashboard');
    await page.waitForLoadState('networkidle');

    const rows = page.locator('.dashboard-top-film-row');
    const rowCount = await rows.count();
    if (rowCount > 0 && rowCount < 5) {
      const titleBox = await page.locator('.dashboard-top-films-title').boundingBox();
      const firstRowBox = await rows.first().boundingBox();
      if (titleBox && firstRowBox) {
        const gap = firstRowBox.y - (titleBox.y + titleBox.height);
        expect(
          gap,
          `Khoảng trống giữa tiêu đề và dòng phim đầu tiên là ${Math.round(gap)}px (do CSS justify-content: space-between + height cố định 368px)`
        ).toBeLessThanOrEqual(40);
      }
    }
  });

  test('TC-DB-06 [REGRESSION BUG]: KPI MAU/Người dùng mới phải hiển thị đúng khi API trả newUsers > 0', async ({ page }) => {
    await ensureAdminLoggedIn(page, '/dashboard');

    const monthBtn = page.locator('.dashboard-filter-bar button.filter-time-btn', { hasText: 'Theo Tháng' });
    const [res] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/dashboard-reports/summary') && r.url().includes('period=month')),
      monthBtn.click(),
    ]);
    const payload = await res.json();
    const newUsers = payload?.data?.users?.newUsers ?? payload?.users?.newUsers ?? 0;

    const userCardText = await page
      .locator('.dashboard-overview-layout .stat-cards-grid .stat-card')
      .nth(2)
      .innerText();

    if (newUsers > 0) {
      expect(
        userCardText,
        `API trả newUsers=${newUsers} nhưng thẻ KPI User không hiển thị số user mới (${userCardText})`
      ).not.toContain('— người dùng mới');
    }
  });

  test('TC-DB-07 [REGRESSION BUG]: Định dạng % tăng trưởng không sai ngữ nghĩa (▲ 0% hoặc ▼ -XX%)', async ({ page }) => {
    await ensureAdminLoggedIn(page, '/dashboard');
    await page.waitForLoadState('networkidle');

    const cardsText = await page.locator('.dashboard-overview-layout .stat-cards-grid').innerText();
    expect(cardsText, 'Không nên hiển thị mũi tên tăng xanh cho 0% (▲ 0%)').not.toMatch(/▲\s*0%/);

    // Chuyển sang Hôm Nay để kiểm tra dấu âm lặp ▼ -XX%
    const todayBtn = page.locator('.dashboard-filter-bar button.filter-time-btn', { hasText: 'Hôm Nay' });
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/dashboard-reports/summary')),
      todayBtn.click(),
    ]);
    const todayCardsText = await page.locator('.dashboard-overview-layout .stat-cards-grid').innerText();
    expect(todayCardsText, 'Không được lặp dấu âm (▼ -XX%)').not.toMatch(/▼\s*-/);
  });

  test('TC-DB-08 [REGRESSION BUG]: Date picker biểu đồ không được gọi API cho ngày tương lai', async ({ page }) => {
    await ensureAdminLoggedIn(page, '/dashboard');

    const futureDate = '2026-12-25';
    let calledFutureApi = false;
    page.on('request', (req) => {
      if (req.url().includes('/dashboard-reports/hourly-views') && req.url().includes(futureDate)) {
        calledFutureApi = true;
      }
    });

    const dateInput = page.locator('.chart-date-picker input[type="date"]');
    await expect(dateInput).toBeVisible();
    await dateInput.fill(futureDate);
    await dateInput.dispatchEvent('change');
    await page.waitForTimeout(1000);

    expect(calledFutureApi, 'FE phải chặn ngày tương lai, không được gọi API hourly-views với ngày vượt quá hôm nay').toBe(false);
  });

  test('TC-DB-09: Đối chiếu chéo trang User (www.vipshort.org) không lỗi tải và khớp phim thật', async ({ page }) => {
    await page.goto(USER_SITE_URL, { waitUntil: 'networkidle' });
    const bodyText = await page.locator('body').innerText();
    expect(bodyText.length).toBeGreaterThan(50);
    // Kiểm tra phim thật đang có trên hệ thống xuất hiện trên trang User
    expect(bodyText).toContain('Bác Sĩ Chữa Trị Là Ma Cà Rồng');
  });
});
