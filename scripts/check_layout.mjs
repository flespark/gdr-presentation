#!/usr/bin/env node
/**
 * Playwright DOM geometry checker for Slidev decks.
 *
 * Connects to a running Slidev dev/preview server (default http://localhost:3030)
 * and checks every slide for:
 *  - Vertical / horizontal content clipping against the slide canvas (ignores
 *    intentional negative-offset pseudo-elements like `.slidev-layout::after` watermark)
 *  - Excess bottom whitespace on standard content slides
 *  - Multi-column grid vertical misalignment (top/bottom delta > threshold)
 *
 * Usage:
 *   pnpm dev                          # in terminal 1
 *   pnpm check:layout                 # in terminal 2 (or pass --url http://localhost:3030)
 *   pnpm check:layout -- --strict     # treat warnings as errors
 */

import { chromium } from 'playwright-chromium'

function parseArgs(argv) {
  const opts = {
    url: 'http://localhost:3030',
    strict: false,
    minFill: 0.65,
    minBottomMarginPx: 18,
    alignTolerancePx: 8,
  }
  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i]
    if (arg === '--url' && argv[i + 1]) opts.url = argv[++i].replace(/\/$/, '')
    else if (arg === '--strict') opts.strict = true
    else if (arg === '--min-fill' && argv[i + 1]) opts.minFill = Number(argv[++i])
    else if (arg === '--align-tol' && argv[i + 1]) opts.alignTolerancePx = Number(argv[++i])
  }
  return opts
}

async function inspectSlide(page, slideNo, opts) {
  return await page.evaluate(({ slideNo, minFill, minBottomMarginPx, alignTolerancePx }) => {
    // Pick the active visible slide layout matching slideNo
    const candidates = [
      ...document.querySelectorAll(`.slidev-page-${slideNo} .slidev-layout`),
      ...document.querySelectorAll('.slidev-layout'),
    ]
    const layout = candidates.find((el) => {
      const r = el.getBoundingClientRect()
      const s = window.getComputedStyle(el)
      return r.width > 100 && r.height > 100 && s.display !== 'none' && s.visibility !== 'hidden'
    })

    if (!layout) {
      return { slideNo, skipped: true, reason: 'no visible .slidev-layout found' }
    }

    const classes = Array.from(layout.classList)
    const isFullImage = classes.includes('wb-full-image') || classes.includes('full')
    const isSparseByDesign =
      slideNo === 1 ||
      classes.includes('cover') ||
      classes.includes('section') ||
      classes.includes('center') ||
      classes.includes('statement') ||
      classes.includes('end')

    if (isFullImage) {
      return { slideNo, skipped: true, reason: 'full-image slide', errors: [], warnings: [] }
    }

    const rect = layout.getBoundingClientRect()
    const scaleX = rect.width / (layout.clientWidth || rect.width || 1)
    const scaleY = rect.height / (layout.clientHeight || rect.height || 1)
    const errors = []
    const warnings = []

    // Measure actual visible content elements rather than `layout.scrollHeight`,
    // because `.slidev-layout::after` (the half-cropped bottom-right watermark
    // with `right: -52px; bottom: -52px`) intentionally extends past the box
    // and inflates `scrollHeight`/`scrollWidth` by +52px on every slide.
    let maxBottom = rect.top
    let maxRight = rect.left
    let deepestLabel = ''

    const contentSelector = [
      'h1', 'h2', 'h3', 'h4', 'p', 'li', 'table', 'pre', 'blockquote',
      'img', 'svg', 'canvas', 'iframe',
      '.callout', '.callout-warn', '.wb-guard', '.wb-sticky',
      '.wb-card-mint', '.wb-card-amber', '.wb-tag',
    ].join(', ')

    for (const el of layout.querySelectorAll(contentSelector)) {
      const style = window.getComputedStyle(el)
      if (style.display === 'none' || style.visibility === 'hidden' || Number(style.opacity) === 0) continue
      const r = el.getBoundingClientRect()
      if (r.width < 1 || r.height < 1) continue

      // Also detect internal overflow inside code blocks / tables
      if (el.tagName === 'PRE' && el.scrollWidth > el.clientWidth + 4) {
        warnings.push(`code block horizontal scroll (+${Math.round(el.scrollWidth - el.clientWidth)}px)`)
      }

      if (r.bottom > maxBottom) {
        maxBottom = r.bottom
        deepestLabel = el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.trim().split(/\s+/)[0] : '')
      }
      if (r.right > maxRight) {
        maxRight = r.right
      }
    }

    const bottomMarginPx = Math.round((rect.bottom - maxBottom) / (scaleY || 1))
    const rightMarginPx = Math.round((rect.right - maxRight) / (scaleX || 1))
    const bottomFillRatio = Number(((maxBottom - rect.top) / (rect.height || 1)).toFixed(3))

    if (bottomMarginPx < 0) {
      errors.push(`content clipped at bottom (${bottomMarginPx}px, deepest=${deepestLabel})`)
    } else if (bottomMarginPx < minBottomMarginPx) {
      warnings.push(`tight bottom margin (${bottomMarginPx}px < ${minBottomMarginPx}px)`)
    }

    if (rightMarginPx < 0) {
      errors.push(`content clipped at right (${rightMarginPx}px)`)
    }

    if (!isSparseByDesign && bottomFillRatio < minFill) {
      warnings.push(`large bottom whitespace (fill ${(bottomFillRatio * 100).toFixed(1)}% < ${(minFill * 100).toFixed(0)}%)`)
    }

    // Multi-column grid alignment check (compare side-by-side tall content columns)
    for (const grid of layout.querySelectorAll('.grid')) {
      const cols = Array.from(grid.children).filter((el) => {
        const r = el.getBoundingClientRect()
        return r.width > 40 && r.height > 80
      })
      if (cols.length === 2) {
        const r0 = cols[0].getBoundingClientRect()
        const r1 = cols[1].getBoundingClientRect()
        if (r0.right <= r1.left + 2 || r1.right <= r0.left + 2) {
          const topDelta = Math.round(Math.abs(r0.top - r1.top) / (scaleY || 1))
          const botDelta = Math.round(Math.abs(r0.bottom - r1.bottom) / (scaleY || 1))
          if (topDelta > alignTolerancePx) warnings.push(`grid top misaligned (Δ${topDelta}px)`)
          if (botDelta > alignTolerancePx) warnings.push(`grid bottom misaligned (Δ${botDelta}px)`)
        }
      }
    }

    return {
      slideNo,
      skipped: false,
      bottomFillPct: Number((bottomFillRatio * 100).toFixed(1)),
      bottomMarginPx,
      errors,
      warnings,
    }
  }, { slideNo, ...opts })
}

async function main() {
  const opts = parseArgs(process.argv.slice(2))
  const browser = await chromium.launch()
  try {
    const page = await browser.newPage({ viewport: { width: 980, height: 551 }, deviceScaleFactor: 2 })
    try {
      await page.goto(`${opts.url}/1`, { waitUntil: 'networkidle', timeout: 8000 })
    } catch {
      console.error(`Cannot reach Slidev at ${opts.url}. Start \`pnpm dev\` first or pass --url <URL>.`)
      process.exit(2)
    }
    await page.waitForTimeout(400)

    let totalSlides = await page.evaluate(() => window.__slidev__?.nav?.total || 0)
    if (!totalSlides) {
      totalSlides = 1
      for (let i = 2; i <= 100; i++) {
        await page.goto(`${opts.url}/${i}`, { waitUntil: 'networkidle' })
        await page.waitForTimeout(150)
        const cur = await page.evaluate(() => {
          const m = window.location.pathname.match(/\/(\d+)$/)
          return m ? Number(m[1]) : 1
        })
        if (cur < i) break
        totalSlides = i
      }
    }

    console.log(`Checking ${totalSlides} slides via Playwright DOM geometry (${opts.url})...\n`)
    let errorCount = 0
    let warnCount = 0

    for (let i = 1; i <= totalSlides; i++) {
      await page.goto(`${opts.url}/${i}`, { waitUntil: 'networkidle' })
      await page.waitForTimeout(250)
      const res = await inspectSlide(page, i, opts)
      if (res.skipped) {
        console.log(`  Slide ${String(i).padStart(2, ' ')}  [SKIP] ${res.reason}`)
        continue
      }
      const status = res.errors.length > 0 ? 'FAIL' : res.warnings.length > 0 ? 'WARN' : 'OK  '
      errorCount += res.errors.length
      warnCount += res.warnings.length
      const detail = [...res.errors.map((e) => `ERR: ${e}`), ...res.warnings.map((w) => `WARN: ${w}`)].join(' | ')
      console.log(
        `  Slide ${String(i).padStart(2, ' ')}  [${status}] fill=${String(res.bottomFillPct).padStart(5, ' ')}%  bottom_margin=${String(res.bottomMarginPx).padStart(3, ' ')}px${detail ? '  -> ' + detail : ''}`
      )
    }

    console.log(`\nSummary: ${errorCount} error(s), ${warnCount} warning(s).`)
    if (errorCount > 0 || (opts.strict && warnCount > 0)) process.exit(1)
  } finally {
    await browser.close()
  }
}

main().catch((err) => {
  console.error(err)
  process.exit(2)
})
