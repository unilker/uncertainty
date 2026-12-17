// Renders app/assets/logo/logo.svg to the icons of the application on every platform, so that all of them show
// the same logo.
//   node tools/logo/render_icons.js        (from the repository root; needs playwright and ImageMagick)
//
// Written files:
//   app/assets/logo/logo.png                          512 px, used in the interface
//   app/windows/runner/resources/app_icon.ico         16-256 px
//   app/macos/.../AppIcon.appiconset/app_icon_*.png   16-1024 px, with the margin of macOS icons
//   app/ios/.../AppIcon.appiconset/Icon-App-*.png     20-1024 px, square and without transparency (iOS rounds
//                                                     the corners itself)
//   app/ios/.../LaunchImage.imageset/LaunchImage*.png the mark alone, shown on the navy launch screen
//   app/android/.../mipmap-*/ic_launcher.png          48-192 px, for Android 7 and earlier
//   app/android/.../mipmap-*/ic_launcher_foreground.png  the mark alone for the adaptive icon of Android 8 and
//                                                     later (the navy background is a colour resource)
//   app/android/.../mipmap-*/launch_logo.png          the mark alone, shown on the navy launch screen
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const fs = require('fs');
const os = require('os');
const path = require('path');

const NAVY = '#1B2F5E';

(async () => {
  const svg = fs.readFileSync('app/assets/logo/logo.svg', 'utf8');
  const open = svg.match(/<svg[^>]*>/)[0];
  const inner = svg.slice(svg.indexOf(open) + open.length, svg.lastIndexOf('</svg>'));
  const square = inner.match(/<rect[^>]*\/>/)[0];
  if (!square.includes(NAVY)) throw new Error('the first rectangle of the logo is not the navy square');
  const mark = inner.replace(square, '');
  const wrap = (body) => `${open}${body}</svg>`;
  // The mark is centred at (256, 254) and 304 x 348 units large, lines included.
  const scaled = (body, k, cy) => `<g transform="translate(256 256) scale(${k}) translate(-256 ${-cy})">${body}</g>`;
  const variants = {
    // The logo as drawn: a navy square with round corners.
    logo: svg,
    // The logo with the margin that the icons of macOS keep around their shape.
    padded: wrap(scaled(inner, 0.82, 256)),
    // A full navy square: iOS cuts the corners itself and does not accept transparency.
    square: wrap(`<rect width="512" height="512" fill="${NAVY}"/>${mark}`),
    // The mark alone inside the safe zone of an adaptive icon (the inner 61 % of the canvas).
    foreground: wrap(scaled(mark, 0.66, 254)),
    // The mark alone, filling the canvas, for the launch screens.
    mark: wrap(scaled(mark, 1.4, 254)),
  };

  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'logo-'));
  const browser = await chromium.launch();
  const render = async (variant, size, file, { opaque = false } = {}) => {
    const page = await browser.newPage({ viewport: { width: size, height: size } });
    const body = variants[variant].replace('<svg ', `<svg width="${size}" height="${size}" `);
    await page.setContent(`<html><body style="margin:0;background:transparent">${body}</body></html>`);
    fs.mkdirSync(path.dirname(file), { recursive: true });
    await page.screenshot({ path: file, omitBackground: true, clip: { x: 0, y: 0, width: size, height: size } });
    await page.close();
    // Without an alpha channel, as the App Store requires.
    if (opaque) execFileSync('convert', [file, '-background', NAVY, '-alpha', 'remove', '-alpha', 'off', `PNG24:${file}`]);
  };

  // Interface and Windows.
  await render('logo', 512, 'app/assets/logo/logo.png');
  const ico = [];
  for (const s of [16, 20, 24, 32, 40, 48, 64, 128, 256]) {
    const f = path.join(tmp, `icon-${s}.png`);
    await render('logo', s, f);
    ico.push(f);
  }
  execFileSync('convert', [...ico, 'app/windows/runner/resources/app_icon.ico']);

  // macOS.
  for (const s of [16, 32, 64, 128, 256, 512, 1024]) {
    await render('padded', s, `app/macos/Runner/Assets.xcassets/AppIcon.appiconset/app_icon_${s}.png`);
  }

  // iOS: the sizes of Contents.json (points x scale).
  const ios = 'app/ios/Runner/Assets.xcassets';
  for (const [points, scales] of [[20, [1, 2, 3]], [29, [1, 2, 3]], [40, [1, 2, 3]], [60, [2, 3]], [76, [1, 2]], [83.5, [2]], [1024, [1]]]) {
    for (const k of scales) {
      await render('square', Math.round(points * k), `${ios}/AppIcon.appiconset/Icon-App-${points}x${points}@${k}x.png`, { opaque: true });
    }
  }
  for (const [k, suffix] of [[1, ''], [2, '@2x'], [3, '@3x']]) {
    await render('mark', 120 * k, `${ios}/LaunchImage.imageset/LaunchImage${suffix}.png`);
  }

  // Android: densities mdpi to xxxhdpi.
  const res = 'app/android/app/src/main/res';
  for (const [density, k] of [['mdpi', 1], ['hdpi', 1.5], ['xhdpi', 2], ['xxhdpi', 3], ['xxxhdpi', 4]]) {
    await render('logo', 48 * k, `${res}/mipmap-${density}/ic_launcher.png`);
    await render('foreground', 108 * k, `${res}/mipmap-${density}/ic_launcher_foreground.png`);
    await render('mark', 120 * k, `${res}/mipmap-${density}/launch_logo.png`);
  }

  await browser.close();
  console.log('wrote the icons of the interface, Windows, macOS, iOS and Android');
})();
