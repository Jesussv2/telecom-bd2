const { chromium } = require(process.env.BD2_PLAYWRIGHT || '../web/node_modules/playwright');
module.exports = {
  chromium,
  launch: () =>
    chromium.launch({
      headless: true,
      ...(process.env.BD2_BROWSER_CHANNEL === 'bundled'
        ? {}
        : { channel: process.env.BD2_BROWSER_CHANNEL || 'chrome' }),
    }),
};
