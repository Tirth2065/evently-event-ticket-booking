import { mkdir } from 'node:fs/promises'
import { resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from '../frontend/node_modules/playwright-core/index.mjs'

const projectRoot = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const outputDir = resolve(projectRoot, 'screenshots')
const baseUrl = process.env.APP_URL || 'http://127.0.0.1:5173'
const executablePath = process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'

await mkdir(outputDir, { recursive: true })
const browser = await chromium.launch({ headless: true, executablePath })
try {
  const desktop = await browser.newPage({ viewport: { width: 1440, height: 1100 }, deviceScaleFactor: 1 })
  await desktop.goto(baseUrl, { waitUntil: 'networkidle' })
  await desktop.getByRole('heading', { name: 'On the calendar.' }).waitFor()
  await desktop.getByRole('heading', { name: 'After Hours at the Museum' }).waitFor()
  await desktop.screenshot({ path: resolve(outputDir, 'evently-desktop.png'), fullPage: true, animations: 'disabled' })

  const mobile = await browser.newPage({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true })
  await mobile.goto(baseUrl, { waitUntil: 'networkidle' })
  await mobile.getByRole('heading', { name: 'After Hours at the Museum' }).waitFor()
  await mobile.screenshot({ path: resolve(outputDir, 'evently-mobile.png'), fullPage: true, animations: 'disabled' })
  console.log('Saved desktop and mobile screenshots to screenshots/.')
} finally {
  await browser.close()
}
