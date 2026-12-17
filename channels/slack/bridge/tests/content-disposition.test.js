const { describe, it } = require('node:test');
const assert = require('node:assert');
const http = require('node:http');

const { contentDisposition } = require('../lib/content-disposition');

const MAC_SCREENSHOT = 'Screenshot 2026-12-10 at 11.00.35\u202FAM.png';

function extendedName(header) {
  const match = /filename\*=UTF-8''([^;\s]+)/.exec(header);
  return match && decodeURIComponent(match[1]);
}

function plainName(header) {
  const match = /filename="([^"]*)"/.exec(header);
  return match && match[1];
}

async function servedHeader(name) {
  const server = http.createServer((req, res) => {
    res.setHeader('Content-Disposition', contentDisposition(name));
    res.end('ok');
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  try {
    const res = await fetch(`http://127.0.0.1:${server.address().port}/files/F1`);
    assert.strictEqual(res.status, 200);
    return res.headers.get('content-disposition');
  } finally {
    await new Promise(resolve => server.close(resolve));
  }
}

describe('contentDisposition', () => {
  it('a raw macOS screenshot name is what Node refuses as a header value', () => {
    assert.throws(
      () => http.validateHeaderValue('Content-Disposition', `attachment; filename="${MAC_SCREENSHOT}"`),
      { code: 'ERR_INVALID_CHAR' },
    );
  });

  it('a real Node response carries a macOS screenshot name with U+202F', async () => {
    const header = await servedHeader(MAC_SCREENSHOT);
    assert.strictEqual(extendedName(header), MAC_SCREENSHOT);
    assert.strictEqual(plainName(header), 'Screenshot 2026-12-10 at 11.00.35_AM.png');
  });

  it('keeps quotes, backslashes, control characters and other scripts out of the plain name', async () => {
    const name = 'a"b\\c\td\u00e9\u65e5\u{1F600}.txt';
    const header = await servedHeader(name);
    assert.strictEqual(extendedName(header), name);
    assert.match(plainName(header), /^[\x20-\x7e]+$/);
    assert.doesNotMatch(plainName(header), /["\\]/);
  });

  it('percent-encodes the characters RFC 5987 does not allow bare', () => {
    const header = contentDisposition("it's (draft) *v2*.pdf");
    assert.match(header, /filename\*=UTF-8''it%27s%20%28draft%29%20%2Av2%2A\.pdf$/);
    assert.strictEqual(extendedName(header), "it's (draft) *v2*.pdf");
  });

  it('leaves a plain ASCII name unchanged in both parameters', () => {
    assert.strictEqual(
      contentDisposition('report.pdf'),
      "attachment; filename=\"report.pdf\"; filename*=UTF-8''report.pdf",
    );
  });
});
