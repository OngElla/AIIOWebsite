const { chromium } = require('playwright');
const path = require('path');

(async () => {
  const browser = await chromium.launch({ headless: true, executablePath: 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe' });
  for (const month of ['september', 'october']) {
    const page = await browser.newPage();
    const html = path.resolve(`tmp_monthly_comments/qa/${month}.html`).replace(/\\/g, '/');
    await page.goto('file:///' + html, { waitUntil: 'load' });
    await page.pdf({ path: path.resolve(`tmp_monthly_comments/qa/${month}.pdf`), format: 'Letter', printBackground: true, preferCSSPageSize: true });
    await page.close();
  }
  await browser.close();
})();
