const { test, expect } = require('@playwright/test');
const { ensureAdminLoggedIn, attachErrorCollectors } = require('./helpers/auth');

test.describe('Quản Lý Báo Cáo & Thống Kê (/reports) - Vipshort Back Office', () => {
  test('TC-RP-01: Tải trang thành công, 4 API analytics trả 200 OK và hiển thị đủ 3 tab', async ({ page }) => {
    const { consoleErrors, apiErrors } = attachErrorCollectors(page);

    const summaryP = page.waitForResponse((r) => r.url().includes('/films/analytics/summary') && r.status() === 200);
    const filmsP = page.waitForResponse((r) => r.url().includes('/films/analytics/films') && r.status() === 200);
    const catsP = page.waitForResponse((r) => r.url().includes('/films/analytics/categories') && r.status() === 200);
    const retP = page.waitForResponse((r) => r.url().includes('/films/analytics/returning-user-rate') && r.status() === 200);

    await ensureAdminLoggedIn(page, '/reports');
    await Promise.all([summaryP, filmsP, catsP, retP]);

    await expect(page.locator('h1.page-title')).toContainText('Quản Lý Báo Cáo');
    await expect(page.locator('button', { hasText: 'Báo Cáo Hiệu Suất Từng Phim' })).toBeVisible();
    await expect(page.locator('button', { hasText: 'Báo Cáo Hành Vi & User' })).toBeVisible();
    await expect(page.locator('button', { hasText: 'Báo Cáo Tỷ Trọng Thể Loại' })).toBeVisible();

    expect(apiErrors, 'Không được có lỗi API 4xx/5xx khi tải trang').toEqual([]);
    expect(consoleErrors, 'Không được có lỗi JS Console khi tải trang').toEqual([]);
  });

  test('TC-RP-02: Tìm kiếm theo tên phim (có kết quả & không có kết quả) hoạt động đúng', async ({ page }) => {
    await ensureAdminLoggedIn(page, '/reports');
    const searchInput = page.locator('input.report-search-input');

    // Lấy tên 1 phim thật đang hiển thị ở dòng 1 (hoặc tìm "Chiikawa" trên TEST)
    const firstRowVisible = await page.locator('table tbody tr').first().isVisible().catch(() => false);
    const keyword = firstRowVisible ? 'Chiikawa' : 'Ma Cà Rồng';

    await searchInput.fill(keyword);
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/films/analytics/films') && r.status() === 200),
      searchInput.press('Enter'),
    ]);
    const matchCount = await page.locator('table tbody tr').count();
    expect(matchCount, `Tìm kiếm "${keyword}" phải trả về ít nhất 1 kết quả`).toBeGreaterThanOrEqual(1);

    // Tìm không khớp
    await searchInput.fill('khong-ton-tai-xyz999');
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/films/analytics/films') && r.status() === 200),
      searchInput.press('Enter'),
    ]);
    await expect(page.locator('table tbody tr')).toHaveCount(0);
  });

  test('TC-RP-03: Lọc theo thể loại và bấm Đặt lại mặc định khôi phục đúng trạng thái', async ({ page }) => {
    await ensureAdminLoggedIn(page, '/reports');

    const categorySelect = page.locator('.report-filter-row select.filter-month-select').last();
    const applyBtn = page.locator('button.report-apply-btn');

    // Chọn 1 thể loại không có phim (VD: Hài hước nếu có, hoặc option thứ 2)
    const optionValues = await categorySelect.locator('option').evaluateAll((opts) =>
      opts.map((o) => ({ value: o.value, text: o.textContent || '' }))
    );
    const nonAllOption = optionValues.find((o) => o.value !== 'all' && o.text.includes('Hài')) || optionValues[1];
    expect(nonAllOption).toBeTruthy();

    await categorySelect.selectOption(nonAllOption.value);
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/films/analytics/films') && r.status() === 200),
      applyBtn.click(),
    ]);

    // Bấm Đặt lại mặc định
    const resetBtn = page.locator('.report-filter-head button.btn-secondary', { hasText: 'Đặt lại mặc định' });
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/films/analytics/films') && r.status() === 200),
      resetBtn.click(),
    ]);
    await expect(categorySelect).toHaveValue('all');
  });

  test('TC-RP-04: Phân trang (chuyển Trang 1 -> Trang 2) và đổi limit=20 hoạt động đúng', async ({ page }) => {
    await ensureAdminLoggedIn(page, '/reports');

    const nextBtn = page.locator('button', { hasText: 'Sau' });
    if (await nextBtn.isEnabled()) {
      await Promise.all([
        page.waitForResponse((r) => r.url().includes('/films/analytics/films') && r.url().includes('page=2')),
        nextBtn.click(),
      ]);
      await expect(page.locator('body')).toContainText('Trang 2');
    }

    const limitSelect = page.locator('select[aria-label="Hiển thị"]');
    await expect(limitSelect).toBeVisible();

    const [res] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/films/analytics/films') && r.url().includes('limit=20')),
      limitSelect.selectOption('20'),
    ]);
    expect(res.status()).toBe(200);
  });

  test('TC-RP-05 [REGRESSION BUG]: Chọn tháng ở chế độ Theo Tháng không được trễ 1 nhịp (React stale state)', async ({ page }) => {
    await ensureAdminLoggedIn(page, '/reports');

    const monthModeBtn = page.locator('.report-filter-row .filter-time-group button.filter-time-btn', {
      hasText: 'Theo Tháng',
    });
    await monthModeBtn.click();

    // Dropdown tháng xuất hiện đầu tiên trong .report-filter-row
    const monthSelect = page.locator('.report-filter-row select.filter-month-select').first();
    await expect(monthSelect).toBeVisible();

    const monthOpts = await monthSelect.locator('option').evaluateAll((opts) => opts.map((o) => o.value));
    expect(monthOpts.length).toBeGreaterThanOrEqual(2);

    const targetMonth = monthOpts[1]; // VD: "2026-11"
    const [apiRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/films/analytics/summary')),
      monthSelect.selectOption(targetMonth),
    ]);

    const reqUrl = apiRes.url();
    expect(
      reqUrl,
      `Đã chọn tháng ${targetMonth} nhưng API lại gửi sai khoảng ngày (${reqUrl}) - lỗi trễ 1 nhịp state!`
    ).toContain(`from=${targetMonth}-01`);

    const badgeText = await page.locator('.report-filter-head-title .badge').innerText();
    const [yr, mo] = targetMonth.split('-');
    expect(
      badgeText,
      `Badge Kỳ lọc (${badgeText}) phải khớp ngay tháng vừa chọn (${mo}/${yr})`
    ).toContain(`${mo}/${yr}`);
  });

  test('TC-RP-06 [REGRESSION BUG]: Nhập Từ ngày > Đến ngày phải chặn ở Client, không gửi 4x HTTP 400 & không giữ sai Tổng phim', async ({ page }) => {
    const { apiErrors } = attachErrorCollectors(page);
    await ensureAdminLoggedIn(page, '/reports');

    const dateInputs = page.locator('.report-day-inputs input.report-input-date[type="date"]');
    await dateInputs.nth(0).fill('2026-12-10');
    await dateInputs.nth(1).fill('2026-12-01');

    const applyBtn = page.locator('button.report-apply-btn');
    await applyBtn.click();
    await page.waitForTimeout(1500);

    expect(
      apiErrors.length,
      `FE không validate khoảng ngày ngược, đã bắn ${apiErrors.length} lỗi HTTP 400 lên server!`
    ).toBe(0);

    const badgeText = await page.locator('.report-filter-head-title .badge').innerText();
    expect(badgeText, 'Badge không được hiển thị khoảng ngày ngược 10/12 → 01/12').not.toContain('10/12/2026 → 01/12/2026');
  });

  test('TC-RP-07 [REGRESSION BUG]: Tổng lượt xem tháng hiện tại giữa Dashboard và Reports phải nhất quán', async ({ page }) => {
    // 1. Lấy tổng lượt xem tháng hiện tại từ Dashboard
    await ensureAdminLoggedIn(page, '/dashboard');
    const monthBtn = page.locator('.dashboard-filter-bar button.filter-time-btn', { hasText: 'Theo Tháng' });
    const [dashRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/dashboard-reports/summary') && r.url().includes('period=month')),
      monthBtn.click(),
    ]);
    const dashJson = await dashRes.json();
    const dashViews = dashJson?.data?.views?.total ?? dashJson?.views?.total ?? -1;

    // 2. Lấy tổng lượt xem kỳ hiện tại (đầu tháng -> hôm nay) từ Reports
    const [repRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/films/analytics/summary') && r.status() === 200),
      page.goto('/reports', { waitUntil: 'networkidle' }),
    ]);
    const repJson = await repRes.json();
    const repViews = repJson?.data?.totalViews ?? repJson?.totalViews ?? -1;

    expect(
      repViews,
      `Lệch số liệu giữa Dashboard (${dashViews} views) và Reports (${repViews} views) trong cùng tháng!`
    ).toBe(dashViews);
  });

  test('TC-RP-08 [REGRESSION BUG]: User mới kích hoạt trên Reports phải khớp newUsers trên Dashboard', async ({ page }) => {
    await ensureAdminLoggedIn(page, '/dashboard');
    const monthBtn = page.locator('.dashboard-filter-bar button.filter-time-btn', { hasText: 'Theo Tháng' });
    const [dashRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/dashboard-reports/summary') && r.url().includes('period=month')),
      monthBtn.click(),
    ]);
    const dashJson = await dashRes.json();
    const dashNewUsers = dashJson?.data?.users?.newUsers ?? dashJson?.users?.newUsers ?? 0;

    const [repRes] = await Promise.all([
      page.waitForResponse((r) => r.url().includes('/films/analytics/summary') && r.status() === 200),
      page.goto('/reports', { waitUntil: 'networkidle' }),
    ]);
    const repJson = await repRes.json();
    const repNewUsers = repJson?.data?.newUsers ?? repJson?.data?.newActivatedUsers ?? repJson?.newUsers ?? 0;

    expect(
      repNewUsers,
      `Lệch User mới giữa Dashboard API (${dashNewUsers}) và Reports API (${repNewUsers})`
    ).toBe(dashNewUsers);
  });

  test('TC-RP-09 [REGRESSION BUG]: Tab 2 có dữ liệu Watch Time TB & Tab 3 không cộng trùng lượt xem đa thể loại', async ({ page }) => {
    let summaryViews = 0;
    let categoriesPayload = null;

    page.on('response', async (r) => {
      if (r.url().includes('/films/analytics/summary') && r.status() === 200) {
        const j = await r.json().catch(() => null);
        summaryViews = j?.data?.totalViews ?? j?.totalViews ?? 0;
      }
      if (r.url().includes('/films/analytics/categories') && r.status() === 200) {
        categoriesPayload = await r.json().catch(() => null);
      }
    });

    await ensureAdminLoggedIn(page, '/reports');
    await page.waitForLoadState('networkidle');

    // Kiểm tra Tab 2
    await page.locator('button', { hasText: 'Báo Cáo Hành Vi & User' }).click();
    const tab2Text = await page.locator('main, .page-content, body').first().innerText();
    expect(tab2Text).toContain('THỜI GIAN XEM TRUNG BÌNH');

    // Kiểm tra Tab 3: tổng view các thể loại không bị thổi phồng gấp bội khi 1 phim nhiều tag
    await page.locator('button', { hasText: 'Báo Cáo Tỷ Trọng Thể Loại' }).click();
    const totalAllCatViews =
      categoriesPayload?.data?.totalAllCategoriesViews ?? categoriesPayload?.totalAllCategoriesViews ?? 0;

    if (summaryViews > 0 && totalAllCatViews > 0) {
      expect(
        totalAllCatViews,
        `Tab 3 đang đếm trùng view đa thể loại: totalAllCategoriesViews=${totalAllCatViews} > summaryViews=${summaryViews}`
      ).toBeLessThanOrEqual(summaryViews);
    }
  });

  test('TC-RP-10 [REGRESSION BUG]: Khi tổng lượt xem = 0, không hardcode "▲ 100% phim mở xem miễn phí" và bảng có Empty State', async ({ page }) => {
    await ensureAdminLoggedIn(page, '/reports');

    const searchInput = page.locator('input.report-search-input');
    await searchInput.fill('khong-ton-tai-xyz999');
    await Promise.all([
      page.waitForResponse((r) => r.url().includes('/films/analytics/films') && r.status() === 200),
      searchInput.press('Enter'),
    ]);

    const tbodyText = (await page.locator('table tbody').innerText()).trim();
    expect(tbodyText.length, 'Bảng rỗng cần có thông báo Empty State cho người dùng').toBeGreaterThan(0);

    const kpiSectionText = await page.locator('.stat-cards-grid, .kpi-grid, main').first().innerText();
    if (kpiSectionText.includes('TỔNG LƯỢT XEM TRONG KỲ\n0')) {
      expect(kpiSectionText, 'Không được hardcode 100% khi lượt xem bằng 0').not.toContain(
        '100% phim mở xem miễn phí'
      );
    }
  });
});
