/**
 * Builds an RFC 6266 attachment header that Node's HTTP layer accepts for any file name.
 * `filename=` holds a printable-ASCII fallback; `filename*=` holds the exact name, RFC 5987 encoded.
 * https://www.rfc-editor.org/rfc/rfc6266#section-4.3
 */
function contentDisposition(name) {
  const fallback = name.replace(/[^\x20-\x7e]|["\\]/g, '_');
  const encoded = encodeURIComponent(name).replace(/['()*]/g, c => '%' + c.charCodeAt(0).toString(16).toUpperCase());
  return `attachment; filename="${fallback}"; filename*=UTF-8''${encoded}`;
}

module.exports = { contentDisposition };
