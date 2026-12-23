import { mkdir,writeFile } from 'node:fs/promises'
import { expect,test } from '@playwright/test'

test('record live repository, patch verification and migration evidence',async ({browser})=>{
  test.skip(process.env.CODEATLAS_RECORD !== '1','Local live-recording task')
  test.setTimeout(100_000)
  const output='../docs/demo'
  await mkdir(output,{recursive:true})
  const capture=await browser.newContext({viewport:{width:1440,height:900},recordVideo:{dir:'test-results/video',size:{width:1440,height:900}}})
  const page=await capture.newPage()
  const video=page.video()
  await page.goto('http://127.0.0.1:8000')
  await expect(page.locator('.editor-viewport .code')).toBeVisible()
  const performance=await page.evaluate(()=>{
    const nav=window.performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming
    return {dom_ready_ms:Math.round(nav.domContentLoadedEventEnd),loaded_ms:Math.round(nav.loadEventEnd),
      response_ms:Math.round(nav.responseEnd),viewport:[innerWidth,innerHeight],user_agent:navigator.userAgent}
  })
  await writeFile('../docs/demo/browser-performance.json',JSON.stringify(performance,null,2))
  await page.getByLabel('Question').fill('What happens when quote_parcel receives an unsupported destination?')
  await page.getByRole('button',{name:'Ask',exact:true}).click()
  await expect(page.getByText(/Answer with source evidence/i)).toBeVisible({timeout:35_000})
  await page.screenshot({path:'../docs/screenshots/grounded-answer.png'})
  await page.getByRole('button',{name:/app\/rules.py:8–16/}).first().click()
  await page.getByLabel('Active repository').selectOption('relay-console')
  await page.getByRole('navigation').getByRole('link',{name:'Changes'}).click()
  const verifiedRevision=page.locator('.changes .studio-sidebar').first().getByRole('button',{name:/· passed/}).first()
  await expect(verifiedRevision).toBeVisible()
  await verifiedRevision.click()
  await expect(page.getByRole('button',{name:'Run verification',exact:true})).toBeVisible()
  await page.screenshot({path:'../docs/screenshots/patch-review.png'})
  await page.getByRole('button',{name:'Verification',exact:true}).click()
  await expect(page.getByText(/candidate · passed · exit 0/)).toBeVisible()
  await page.screenshot({path:'../docs/screenshots/verification.png'})
  await page.getByRole('navigation').getByRole('link',{name:'Migrations'}).click()
  await expect(page.getByText('Rollback verified')).toBeVisible()
  await page.getByRole('navigation').getByRole('link',{name:'Velocity'}).click()
  await expect(page.getByRole('table',{name:'Task-level run evidence'})).toBeVisible()
  await capture.close()
  await video?.saveAs(output+'/codeatlas-workbench.webm')
})
