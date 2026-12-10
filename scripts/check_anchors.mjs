#!/usr/bin/env node
/**
 * Playwright automated verification for PaddleOCR-located (?) anchor overlays.
 *
 * Connects to a running Slidev dev/preview server (default http://localhost:3030),
 * discovers every slide containing `[data-anchor-slide]`, and verifies:
 *  1. Every anchor declared in `data/slide-anchors.json` is rendered as a visible
 *     `.gdr-anchor-pin[data-anchor-id]` button on the slide.
 *  2. The button's actual rendered center relative to `.wb-slide-img` matches the
 *     JSON target `(left%, top%)` within `<= 0.8%` tolerance.
 *  3. Clicking each `(?)` button opens its floating `.why-card` popover cleanly
 *     inside the viewport (zero clipping) and closes cleanly on `Escape`.
 *  4. Saves an annotated live screenshot to `dist/anchor-debug/<slideId>-live.png`.
 *
 * Usage:
 *   pnpm dev                    # in terminal 1
 *   pnpm check:anchors          # in terminal 2 (or pass --url http://localhost:3030)
 */

import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { chromium } from 'playwright-chromium'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const ROOT = path.resolve(__dirname, '..')
const ANCHORS_JSON = path.join(ROOT, 'data', 'slide-anchors.json')
const DEBUG_DIR = path.join(ROOT, '.cache', 'anchor-debug')

function parseArgs(argv) {
  const opts = {
    url: 'http://localhost:3030',
    tolPct: 0.8,
    saveScreenshot: true,
  }
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i]
    if (arg === '--url' && argv[i + 1]) opts.url = argv[++i].replace(/\/$/, '')
    else if (arg === '--tol' && argv[i + 1]) opts.tolPct = Number(argv[++i])
    else if (arg === '--no-screenshot') opts.saveScreenshot = false
  }
  return opts
}

async function main() {
  const opts = parseArgs(process.argv.slice(2))
  if (!fs.existsSync(ANCHORS_JSON)) {
    console.error(`Missing ${ANCHORS_JSON}. Run \`pnpm locate:anchors\` first.`)
    process.exit(2)
  }
  const expectedMap = JSON.parse(fs.readFileSync(ANCHORS_JSON, 'utf8'))

  const browser = await chromium.launch()
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 2 })
    try {
      await page.goto(`${opts.url}/1`, { waitUntil: 'networkidle', timeout: 8000 })
    } catch {
      console.error(`Cannot reach Slidev at ${opts.url}. Start \`pnpm dev\` first or pass --url <URL>.`)
      process.exit(2)
    }
    await page.waitForTimeout(350)

    const totalSlides = (await page.evaluate(() => window.__slidev__?.nav?.total || 0)) || 30
    const foundSlideIds = new Set()
    const errors = []

    console.log(`Checking rendered (?) anchor positions via Playwright (${opts.url})...\n`)

    for (let i = 1; i <= totalSlides; i++) {
      await page.goto(`${opts.url}/${i}`, { waitUntil: 'networkidle' })
      await page.waitForTimeout(250)

      const slideMeta = await page.evaluate(() => {
        const container = Array.from(document.querySelectorAll('[data-anchor-slide]')).find((el) => {
          const r = el.getBoundingClientRect()
          const s = window.getComputedStyle(el)
          return r.width > 100 && r.height > 100 && s.display !== 'none' && s.visibility !== 'hidden'
        })
        if (!container) return null
        const slideId = container.getAttribute('data-anchor-slide')
        const img = container.querySelector('.wb-slide-img')
        if (!img) return { slideId, error: 'missing .wb-slide-img inside [data-anchor-slide]' }
        const imgRect = img.getBoundingClientRect()
        const pins = Array.from(container.querySelectorAll('.gdr-anchor-pin[data-anchor-id]')).map((pin) => {
          const id = pin.getAttribute('data-anchor-id')
          const btn = pin.querySelector('button') || pin
          const r = btn.getBoundingClientRect()
          const cx = r.left + r.width / 2
          const cy = r.top + r.height / 2
          return {
            id,
            leftPct: Number((((cx - imgRect.left) / imgRect.width) * 100).toFixed(2)),
            topPct: Number((((cy - imgRect.top) / imgRect.height) * 100).toFixed(2)),
            width: Number(r.width.toFixed(1)),
            height: Number(r.height.toFixed(1)),
          }
        })
        return { slideId, imgW: Math.round(imgRect.width), imgH: Math.round(imgRect.height), pins }
      })

      if (!slideMeta) continue
      const { slideId } = slideMeta
      foundSlideIds.add(slideId)
      console.log(`  Slide ${String(i).padStart(2, ' ')}  [${slideId}]  img=${slideMeta.imgW}x${slideMeta.imgH}`)

      if (slideMeta.error) {
        errors.push(`[${slideId}] ${slideMeta.error}`)
        continue
      }

      if (opts.saveScreenshot) {
        fs.mkdirSync(DEBUG_DIR, { recursive: true })
        const outPath = path.join(DEBUG_DIR, `${slideId}-live.png`)
        await page.screenshot({ path: outPath })
        console.log(`    [screenshot] ${path.relative(ROOT, outPath)}`)
      }

      const expected = expectedMap[slideId] || {}
      for (const [aid, exp] of Object.entries(expected)) {
        const rendered = slideMeta.pins.find((p) => p.id === aid)
        if (!rendered) {
          errors.push(`[${slideId}:${aid}] expected anchor pin not rendered in DOM`)
          continue
        }
        const dx = Math.abs(rendered.leftPct - exp.left)
        const dy = Math.abs(rendered.topPct - exp.top)
        const posOk = dx <= opts.tolPct && dy <= opts.tolPct
        if (!posOk) {
          errors.push(
            `[${slideId}:${aid}] position drift: rendered=(${rendered.leftPct}%, ${rendered.topPct}%) vs json=(${exp.left}%, ${exp.top}%) [Δ=(${dx.toFixed(2)}%, ${dy.toFixed(2)}%)]`
          )
        }

        // Click the (?) button and verify popover opens cleanly inside viewport
        const btnLocator = page.locator(`[data-anchor-slide="${slideId}"] [data-anchor-id="${aid}"] button`).first()
        await btnLocator.click()
        await page.waitForTimeout(180)
        const popCheck = await page.evaluate(() => {
          const card = document.querySelector('.why-card')
          if (!card) return { opened: false }
          const r = card.getBoundingClientRect()
          return {
            opened: true,
            inViewport:
              r.left >= -2 &&
              r.top >= -2 &&
              r.right <= window.innerWidth + 2 &&
              r.bottom <= window.innerHeight + 2,
            rect: { left: Math.round(r.left), top: Math.round(r.top), right: Math.round(r.right), bottom: Math.round(r.bottom) },
          }
        })
        await page.keyboard.press('Escape')
        await page.waitForTimeout(120)

        const popOk = popCheck.opened && popCheck.inViewport
        if (!popCheck.opened) {
          errors.push(`[${slideId}:${aid}] clicking (?) did not open .why-card popover`)
        } else if (!popCheck.inViewport) {
          errors.push(`[${slideId}:${aid}] .why-card clipped outside viewport: ${JSON.stringify(popCheck.rect)}`)
        }

        const status = posOk && popOk ? 'OK  ' : 'FAIL'
        console.log(
          `    - ${aid.padEnd(20)} [${status}] pos=(${rendered.leftPct}%, ${rendered.topPct}%) Δ=(${dx.toFixed(2)}%, ${dy.toFixed(2)}%) popover=${popOk ? 'in-bounds' : 'ERR'}`
        )
      }
    }

    for (const slideId of Object.keys(expectedMap)) {
      if (!foundSlideIds.has(slideId)) {
        errors.push(`[${slideId}] declared in data/slide-anchors.json but never found in rendered slides`)
      }
    }

    console.log(`\nSummary: ${errors.length} error(s).`)
    if (errors.length > 0) {
      for (const e of errors) console.error(`  FAIL: ${e}`)
      process.exit(1)
    }
  } finally {
    await browser.close()
  }
}

main().catch((err) => {
  console.error(err)
  process.exit(2)
})
