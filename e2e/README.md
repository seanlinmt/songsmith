# AI-Driven UI Test Suite (Playwright + Midscene.js)

An open-source, AI-native automated UI testing suite built on **Playwright** and **[Midscene.js](https://midscenejs.com)**.

Instead of writing and maintaining brittle CSS/XPath selectors, you write tests using natural language prompts (`aiAction`, `aiAssert`, `aiQuery`, `aiWaitFor`). An AI Vision-Language Model inspects the UI screenshots, identifies interactive elements, plans actions, and verifies assertions like a human user.

---

## Architecture & Reusability

This `e2e/` folder is completely standalone and can be copied directly into **any** web project.

```
e2e/
├── package.json            # Playwright + @midscene/web dependencies
├── playwright.config.ts    # Configured for headless execution & timeouts
├── tsconfig.json           # TypeScript configuration
├── fixture.ts              # Midscene Playwright extension (PlaywrightAiFixture)
├── .env                    # Active LLM endpoint and target APP_URL
├── .env.example            # Environment template for other projects
├── tests/
│   └── ui_navigation.spec.ts  # Natural-language AI test specs
└── midscene_run/report/    # Auto-generated interactive visual reports
```

---

## Configuration (`.env`)

Configure your LLM provider and target application:

```env
# Local OpenAI-compatible multimodal endpoint (e.g. GLM-5.3-Flash-EXL3)
MIDSCENE_MODEL_BASE_URL="http://127.0.0.1:18888/v1"
MIDSCENE_MODEL_API_KEY="sk-spark-..."
MIDSCENE_MODEL_NAME="GLM-5.3-Flash-EXL3"
MIDSCENE_MODEL_FAMILY="glm-v"

# Target Web App URL
APP_URL="http://127.0.0.1:8788"
```

To use cloud models instead (OpenAI / Gemini / Qwen):
- **Gemini**: `MIDSCENE_MODEL_FAMILY="gemini"`
- **Qwen2.5-VL**: `MIDSCENE_MODEL_FAMILY="qwen2.5-vl"`
- **Doubao Vision**: `MIDSCENE_MODEL_FAMILY="doubao-vision"`

---

## Writing Tests

Import `test` and `expect` from `../fixture.js`. Test parameters receive Midscene AI helpers directly:

```typescript
import { test, expect } from '../fixture.js';

test('sample AI test flow', async ({ page, aiAction, aiAssert, aiQuery }) => {
  await page.goto('/');

  // Natural language assertions
  await aiAssert('The brand title shows "Songsmith"');
  await aiAssert('There are navigation tabs visible for Create, Library, and Settings');

  // Natural language actions (clicks, inputs, hovers)
  await aiAction('Click the Settings tab in the top navigation');
  await aiAssert('The Settings view is visible with configuration fields');

  // Extract structured data from the visual UI
  const tabs = await aiQuery<string[]>('list of text titles in the top navigation tabs');
  console.log('Navigation tabs detected:', tabs);
});
```

---

## Running Tests

From the `e2e/` directory:

```bash
# Run tests headlessly
npm test

# Run tests in headed browser mode (watch the AI interact in real-time)
npm run test:headed

# Open Playwright interactive UI runner
npm run test:ui
```

### Visual Debugging Reports

Every run automatically produces rich visual inspection reports containing step-by-step screenshots, action bounding boxes, and AI reasoning logs in:
```
e2e/midscene_run/report/*.html
```
Open any generated HTML report in a browser to inspect the visual step timeline.
