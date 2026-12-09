import { createHmac, timingSafeEqual } from 'node:crypto';

// Dedicated service assertion, not a public signup credential.
export function makeVerifier(key, now = Date.now) {
  const seen = new Map();
  return (body, signature) => {
    if (!Buffer.isBuffer(key) || key.length !== 32) return false;
    if (!body || Object.keys(body).sort().join(',') !== 'id,nonce,password,ts') return false;
    const {id,nonce,password,ts} = body;
    if (typeof id !== 'string' || !/^[a-f0-9]{24}$/.test(id) ||
        typeof nonce !== 'string' || !/^[a-f0-9]{32}$/.test(nonce) ||
        typeof password !== 'string' || !/^Aa9![A-Za-z0-9_-]{43}$/.test(password) ||
        !Number.isSafeInteger(ts) || Math.abs(now()-ts)>60000 ||
        typeof signature !== 'string' || !/^[a-f0-9]{64}$/.test(signature)) return false;
    const signed = ['overleaf-provision-v1',id,nonce,String(ts),password].join('\n');
    const expected = createHmac('sha256',key).update(signed).digest();
    if (!timingSafeEqual(expected,Buffer.from(signature,'hex'))) return false;
    for (const [n,expiry] of seen) if (expiry < now()) seen.delete(n);
    if (seen.has(nonce) || seen.size >= 10000) return false;
    seen.set(nonce,ts+60000);
    return true;
  };
}

export function makeHandler({verify,findUser,isReserved,createUser,passwordLoginEnabled}) {
  return async (req,res) => {
    res.setHeader('Cache-Control','no-store');
    if (!verify(req.body,req.get('x-overleaf-assertion')))
      return res.status(403).json({success:false,code:'invalid_assertion'});
    if (!(await passwordLoginEnabled()))
      return res.status(403).json({success:false,code:'password_login_disabled'});
    const name='ol_'+req.body.id;
    try {
      // Never reset, overwrite or promote an existing account.
      if (await findUser(name) || await isReserved(name))
        return res.status(409).json({success:false,code:'identity_exists_or_reserved'});
      const result=await createUser(name,req.body.password,false,undefined,false);
      if (!result || result.isAdmin || result.allowStdioInstall)
        return res.status(409).json({success:false,code:'identity_not_created'});
      return res.status(201).json({success:true});
    } catch {
      return res.status(503).json({success:false,code:'provision_unavailable'});
    }
  };
}
