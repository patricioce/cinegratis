// Lleva a cinegratis.com.ar a quien entre por la dirección interna de
// Cloudflare (cinegratis.pages.dev) o por www. Las vistas previas de cada
// publicación (xxxx.cinegratis.pages.dev) no se tocan.
const CANON = 'cinegratis.com.ar';
const ALIAS = new Set(['cinegratis.pages.dev', 'www.cinegratis.com.ar']);

export async function onRequest(context) {
  const url = new URL(context.request.url);
  if (ALIAS.has(url.hostname)) {
    url.hostname = CANON;
    url.protocol = 'https:';
    url.port = '';
    return Response.redirect(url.toString(), 301);
  }
  return context.next();
}
