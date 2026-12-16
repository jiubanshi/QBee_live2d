/** Optional integration check. Requires Playwright and a Chromium installation. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require(process.env.JIU_PLAYWRIGHT_MODULE || 'playwright');
const root = path.resolve(__dirname, '..');
const output = path.resolve(process.env.JIU_TEST_OUTPUT || path.join(root, 'test-results'));
fs.mkdirSync(output, { recursive: true });

(async () => {
  const browser = await chromium.launch({
    headless: true,
    ...(process.env.JIU_CHROME ? { executablePath: process.env.JIU_CHROME } : {}),
    args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'],
  });
  const page = await browser.newPage({ viewport: { width: 1360, height: 960 } });
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', msg => { if (msg.type() === 'error') errors.push(msg.text()); });
  const entry = pathToFileURL(path.join(root, 'dist/pink_demon_rig_preview.html')).href;
  const results = [];
  try {
    for (const cid of ['pink_demon', 'silver_crown', 'blue_rose', 'cyber_diva']) {
      await page.goto(`${entry}?char=${cid}`);
      await page.waitForFunction(() => document.getElementById('statusText').textContent.includes('FPS'));
      await page.locator('#modeIdle').click();
      await page.waitForTimeout(300);
      const result = await page.evaluate(() => {
        const pixels = new Uint8Array(canvas.width * canvas.height * 4);
        gl.readPixels(0, 0, canvas.width, canvas.height, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
        let opaque = 0;
        for (let i = 3; i < pixels.length; i += 4) if (pixels[i] > 32) opaque++;
        return { cid: currentCharId, parts: gpuParts.length, opaque, glError: gl.getError() };
      });
      assert.equal(result.cid, cid);
      assert.ok(result.opaque > 3000, 'Character must be visible');
      assert.equal(result.glError, 0);
      await page.screenshot({ path: path.join(output, `${cid}.png`) });
      await page.locator('#btnBreezeToggle').click();
      await page.locator('#slPhys').fill('1.65');
      await page.locator('#slPhys').dispatchEvent('input');
      assert.equal(await page.evaluate(() => state.PhysStrength), 1.65);
      assert.equal(await page.evaluate(() => state.breezeOn), true);
      for (const expr of ['shy', 'angry', 'tired', 'starry', 'happy']) {
        await page.locator(`[data-expr="${expr}"]`).click();
        await page.waitForTimeout(70);
      }
      await page.locator('#btnWaveR').click();
      await page.waitForTimeout(100);
      await page.locator('#btnWaveBoth').click();
      await page.waitForTimeout(100);
      await page.locator('#btnWaveBoth').click();
      const sweep = await page.evaluate(() => {
        const pose = { mode: state.mode, AngleX: state.AngleX, AngleY: state.AngleY, AngleZ: state.AngleZ };
        state.mode = 'manual';
        let finite = true, maximum = 0;
        for (const yaw of [-20, 20]) for (const pitch of [-15, 15]) for (const roll of [-12, 12]) {
          Object.assign(state, { AngleX: yaw, AngleY: pitch, AngleZ: roll });
          deformAllParts(lastAnimT, 1 / 60);
          for (const p of gpuParts) for (const v of p.posArr) {
            finite &&= Number.isFinite(v);
            maximum = Math.max(maximum, Math.abs(v));
          }
        }
        Object.assign(state, pose);
        return { finite, maximum };
      });
      assert.ok(sweep.finite && sweep.maximum < 2000);
      results.push({ ...result, ...sweep });
    }
    const duo = await page.evaluate(() => {
      state.duoMode = true;
      state.duoCharL = 'pink_demon'; state.duoCharR = 'cyber_diva';
      withCharacterContext(state.duoCharL, () => deformAllParts(lastAnimT, 1 / 60));
      withCharacterContext(state.duoCharR, () => deformAllParts(lastAnimT + 0.45, 1 / 60));
      const left = rigGpuCache.pink_demon, right = rigGpuCache.cyber_diva;
      const before = JSON.stringify([left.physics.hairFront.nodes, right.physics.hairFront.nodes]);
      renderFrame(); renderFrame();
      const after = JSON.stringify([left.physics.hairFront.nodes, right.physics.hairFront.nodes]);
      return {
        independent: left.physics !== right.physics && left.history !== right.history &&
          left.skirtPull !== right.skirtPull,
        renderIsPure: before === after,
        glError: gl.getError(),
      };
    });
    assert.ok(duo.independent && duo.renderIsPure);
    assert.equal(duo.glError, 0);
    await page.waitForTimeout(200);
    await page.screenshot({ path: path.join(output, 'duo.png') });
    assert.deepEqual(errors, []);
    const report = { characters: results, duo, errors };
    fs.writeFileSync(path.join(output, 'browser-report.json'), JSON.stringify(report, null, 2));
    console.log(JSON.stringify(report, null, 2));
  } finally {
    await browser.close();
  }
})().catch(e => { console.error(e); process.exitCode = 1; });
