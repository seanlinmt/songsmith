import { test, expect } from '../fixture.js';

test.describe('Songsmith Specification-Driven AI UI Test Suite', () => {

  test('01: AI element discovery - catalogue all interactive controls on Create screen', async ({
    page,
    aiQuery,
    aiAssert,
  }) => {
    await page.goto('/');

    // 1. Visual assertion of initial shell
    await aiAssert('The brand title shows "Songsmith" with "LOCAL STUDIO" badge');

    // 2. Discover and catalogue interactive elements using AI vision query
    const interactiveElements = await aiQuery<{ name: string; type: string; purpose: string }[]>(
      'List all primary interactive controls visible on this screen (buttons, textboxes, tabs, toggles, sliders) with their name, type, and purpose'
    );
    console.log('\n[AI Discovery] Interactive elements found:\n', JSON.stringify(interactiveElements, null, 2));

    expect(interactiveElements.length).toBeGreaterThan(3);
  });

  test('02: Navigation and view switching specification', async ({
    page,
    aiAssert,
  }) => {
    await page.goto('/');

    // Verify initial Create view is visible
    await expect(page.locator('#viewCreate')).toBeVisible();

    // Click Library tab
    await page.locator('.nav-tab[data-route="library"]').click();
    await expect(page.locator('#viewLibrary')).toBeVisible();
    await expect(page.locator('#viewCreate')).toBeHidden();
    await aiAssert('The Library view is visible showing songs or an empty library notice');

    // Click Settings tab
    await page.locator('.nav-tab[data-route="settings"]').click();
    await expect(page.locator('#viewSettings')).toBeVisible();
    await expect(page.locator('#viewLibrary')).toBeHidden();
    await aiAssert('The Settings view is visible showing configuration fields');

    // Click brand logo to return to Create view
    await page.locator('a[data-od-id="brand"]').click();
    await expect(page.locator('#viewCreate')).toBeVisible();
    await expect(page.locator('#viewSettings')).toBeHidden();
    await aiAssert('The Create view is visible again with song description prompt');
  });

  test('03: Prompt input and character counter specification', async ({
    page,
    aiAssert,
  }) => {
    await page.goto('/');

    const promptInput = page.locator('#promptInput');
    const promptCount = page.locator('#promptCount');

    // Initial counter state
    await expect(promptInput).toBeVisible();
    await expect(promptCount).toHaveText('0 / 2000');

    // Enter song prompt
    const testPrompt = 'Upbeat 80s neon synthwave with driving basslines and female vocals';
    await promptInput.fill(testPrompt);

    // Verify counter updates to exact length
    await expect(promptCount).toHaveText(`${testPrompt.length} / 2000`);
    await aiAssert(`The prompt input contains text about synthwave and the character count shows ${testPrompt.length} / 2000`);
  });

  test('04: Empty prompt validation toast specification', async ({
    page,
    aiAssert,
  }) => {
    await page.goto('/');

    // Clear prompt and trigger Generate
    await page.locator('#promptInput').fill('');
    await page.locator('#generateBtn').click();

    // Toast error should appear
    const toast = page.locator('.toast.err');
    await expect(toast).toBeVisible();
    await expect(toast).toContainText('Describe your song first');
    await aiAssert('An error notification toast is visible stating "Describe your song first"');
  });

  test('05: Style and sonic tag chips specification', async ({
    page,
    aiAssert,
  }) => {
    await page.goto('/');

    const chips = page.locator('#styleChips .chip');
    await expect(chips.first()).toBeVisible();

    // Find and click the Synthwave chip
    const synthChip = chips.filter({ hasText: 'Synthwave' });
    await expect(synthChip).toHaveAttribute('aria-pressed', 'false');

    await synthChip.click();
    await expect(synthChip).toHaveAttribute('aria-pressed', 'true');
    await aiAssert('The "Synthwave" chip is selected with an orange background, and a Style Prompt box is visible below');

    // Click again to toggle off
    await synthChip.click();
    await expect(synthChip).toHaveAttribute('aria-pressed', 'false');
  });

  test('06: Collapsible custom lyrics accordion specification', async ({
    page,
    aiAssert,
  }) => {
    await page.goto('/');

    // Initially lyrics panel is collapsed
    await expect(page.locator('#lyricsPanel')).toHaveCount(0);

    // Click custom lyrics accordion toggle
    await page.locator('#lyricsToggle').click();

    // Lyrics panel expands
    await expect(page.locator('#lyricsPanel')).toBeVisible();
    await expect(page.locator('#lyricsInput')).toBeVisible();
    await expect(page.locator('#writeLyricsBtn')).toBeVisible();

    // Fill lyric sheet
    await page.locator('#lyricsInput').fill('[Verse]\nCity lights blur past the glass…\n\n[Chorus]\nWe run the night');

    // Scroll panel into view and assert visually
    await page.locator('#lyricsPanel').scrollIntoViewIfNeeded();
    await aiAssert('The Custom lyrics section is expanded with a Lyric sheet textarea containing lyrics');
  });

  test('07: Instrumental toggle and duration slider specification', async ({
    page,
    aiAssert,
  }) => {
    await page.goto('/');

    const instSwitch = page.locator('button[data-od-id="instrumental-switch"]');
    const durSlider = page.locator('#durationSlider');
    const durReadout = page.locator('#durationReadout');

    // 1. Instrumental toggle
    await expect(instSwitch).toHaveAttribute('aria-checked', 'false');
    await instSwitch.click();
    await expect(instSwitch).toHaveAttribute('aria-checked', 'true');
    await aiAssert('The Instrumental control displays the label "No vocals"');

    await instSwitch.click();
    await expect(instSwitch).toHaveAttribute('aria-checked', 'false');

    // 2. Duration slider
    await expect(durReadout).toHaveText('0:30');
    await durSlider.fill('60');
    await expect(durReadout).toHaveText('1:00');
    await aiAssert('The duration readout displays 1:00');
  });

  test('08: Server logs drawer specification', async ({
    page,
    aiAssert,
  }) => {
    await page.goto('/');

    // Click the server logs button in top nav
    const logsBtn = page.locator('button[aria-label="Server logs"]');
    await expect(logsBtn).toBeVisible();
    await logsBtn.click();

    // Server logs drawer should open
    const logPanel = page.locator('.log-panel');
    await expect(logPanel).toBeVisible();
    await aiAssert('The Server logs panel or drawer is open displaying log stream details');

    // Close logs drawer with close button
    const closeBtn = logPanel.locator('button[aria-label="Close logs"]');
    if (await closeBtn.isVisible()) {
      await closeBtn.click();
    } else {
      await page.keyboard.press('Escape');
    }
    await expect(logPanel).toBeHidden();
  });

  test('09: Settings view theme switcher and configuration specification', async ({
    page,
    aiAssert,
  }) => {
    await page.goto('/');

    // Navigate to Settings
    await page.locator('.nav-tab[data-route="settings"]').click();
    await expect(page.locator('#viewSettings')).toBeVisible();

    // Switch theme to Light (adds data-theme="light") then Dark (removes data-theme)
    const lightRadio = page.locator('input[name="ss-theme"][value="light"]');
    const darkRadio = page.locator('input[name="ss-theme"][value="dark"]');

    await lightRadio.check({ force: true });
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');

    await darkRadio.check({ force: true });
    await expect(page.locator('html')).not.toHaveAttribute('data-theme', 'light');

    // Visual AI assertion of Settings view
    await aiAssert('The Settings view shows theme selection and Endpoints & models configuration fields');
  });

});
