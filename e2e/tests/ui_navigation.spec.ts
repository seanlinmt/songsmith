import { test, expect } from '../fixture.js';

test.describe('AI-driven UI Test Suite', () => {
  test('verify branding and navigation flow via AI', async ({
    page,
    aiAction,
    aiAssert,
  }) => {
    await page.goto('/');

    // 1. Assert branding and initial UI state
    await aiAssert('The brand title shows "Songsmith"');
    await aiAssert('There are navigation tabs visible for Create, Library, and Settings');

    // 2. Switch to Settings view via AI action
    await aiAction('Click the Settings tab in the top navigation');
    await aiAssert('The Settings view is visible with configuration fields');

    // 3. Switch back to Create view via AI action
    await aiAction('Click the Create tab in the top navigation');
    await aiAssert('The prompt input area asking to describe your song is visible');
  });

  test('verify custom lyrics toggle via AI', async ({
    page,
    aiAction,
    aiAssert,
  }) => {
    await page.goto('/');

    // Toggle custom lyrics accordion
    await aiAction('Click the Custom lyrics toggle button');
    await aiAssert('A textarea for typing custom lyrics is now visible');
  });
});
