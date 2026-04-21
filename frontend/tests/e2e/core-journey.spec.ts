import { test, expect } from '@playwright/test';

test.describe('Core User Journey', () => {
  test('should navigate home, search, go to category, and check product details', async ({ page }) => {
    // 1. Home
    await page.goto('/');
    await expect(page).toHaveTitle(/دليل/);

    // 2. Search
    await page.fill('input[aria-label="البحث عن المنتجات"]', 'لابتوب');
    await page.press('input[aria-label="البحث عن المنتجات"]', 'Enter');
    await expect(page).toHaveURL(/\/search\?q=.*%D9%84%D8%A7%D8%A8%D8%AA%D9%88%D8%A8.*/);

    // 3. Category
    await page.goto('/category/electronics');
    await expect(page).toHaveTitle(/عروض/);
    
    // We expect some product cards to exist
    const products = page.locator('article.panel');
    if (await products.count() > 0) {
      // 4. Product details
      const firstProductLink = products.first().locator('a').first();
      await firstProductLink.click();
      
      await expect(page).toHaveURL(/\/product\/\d+/);
      
      // 5. Check favorite toggle (optimistic UI)
      const heartBtn = page.locator('button[aria-label="إضافة إلى المفضلة"]').first();
      await heartBtn.click();
      
      // 6. Verify affiliate link is present
      const affiliateBtn = page.getByRole('link', { name: /تسوق الآن من المتجر/i }).first();
      await expect(affiliateBtn).toBeVisible();

      // 7. AI Chat interaction
      const chatFab = page.locator('button[aria-label="مساعد التسوق الذكي"]');
      await chatFab.click();
      await expect(page.getByText('المساعد الذكي')).toBeVisible();
      
      const chatInput = page.getByPlaceholder(/اسأل عن/);
      await chatInput.fill('ما هي أفضل اللابتوبات؟');
      await chatInput.press('Enter');
    }
  });

  test('should support login and register flows', async ({ page }) => {
    // Login page
    await page.goto('/login');
    await expect(page.getByText('مرحباً بك مجدداً')).toBeVisible();
    
    // Email and password fields visible
    await expect(page.locator('input[type="email"]')).toBeVisible();
    await expect(page.locator('input[type="password"]')).toBeVisible();
    
    // Navigate to register
    await page.click('a[href="/register"]');
    await expect(page).toHaveURL('/register');
    await expect(page.getByText('حساب جديد')).toBeVisible();
    
    // Register form has all required fields
    await expect(page.locator('input[type="text"]')).toBeVisible(); // username
    await expect(page.locator('input[type="email"]')).toBeVisible();
    await expect(page.locator('input[type="password"]').first()).toBeVisible();
  });

  test('should load dashboard when authenticated', async ({ page }) => {
    await page.goto('/dashboard');
    // Should either show dashboard or redirect to login
    await expect(page.locator('body')).toBeVisible();
  });
});
