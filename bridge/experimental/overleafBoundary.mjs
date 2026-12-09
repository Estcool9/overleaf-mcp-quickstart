export const isOverleafPrincipal = user => typeof user?.username === 'string' && /^ol_[a-f0-9]{24}$/.test(user.username);
export const allowedOverleafResource = (resource,issuer) => {
  try {
    const target=new URL(resource), base=new URL(issuer);
    return target.origin===base.origin && target.pathname==='/mcp/overleaf' && !target.search && !target.hash && !target.username && !target.password;
  } catch { return false; }
};
export const shadowDenied = request => isOverleafPrincipal(request?.subject?.principal) &&
  !(request.resource?.serverName==='overleaf' &&
    /^(server\.(discover|invoke)|tool\.(discover|invoke)|prompt\.(discover|get)|resource\.(discover|read|subscribe|unsubscribe))$/.test(request.action));
export function shadowDashboardAllowed(req) {
  const path=String(req.originalUrl||'').split('?')[0];
  return (req.method==='GET' && path==='/api/auth/user') ||
         (req.method==='PUT' && path==='/api/credentials/overleaf');
}
