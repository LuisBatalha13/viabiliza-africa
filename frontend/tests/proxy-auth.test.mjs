/**
 * Testes unitários Node (V-SEC-01 & V-SEC-02) para frontend/src/proxy.ts.
 * Executa com: node --test tests/proxy-auth.test.mjs
 */
import assert from "node:assert/strict";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import test from "node:test";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const frontendRoot = path.resolve(__dirname, "..");
const require = createRequire(import.meta.url);
const ts = require(path.join(frontendRoot, "node_modules", "typescript"));

const SECRET = "test-jwt-secret-key-0123456789abcdef0123456789abcdef";

function b64url(obj) {
  return Buffer.from(JSON.stringify(obj)).toString("base64url");
}

function signHs256(claims, secret = SECRET, header = { alg: "HS256", typ: "JWT" }) {
  const h = b64url(header);
  const p = b64url(claims);
  const sig = crypto
    .createHmac("sha256", secret)
    .update(`${h}.${p}`)
    .digest("base64url");
  return `${h}.${p}.${sig}`;
}

function makeFakeRequest(pathname, cookies = {}, searchParams = {}) {
  const url = new URL(`https://www.viabiliza-africa.com${pathname}`);
  for (const [k, v] of Object.entries(searchParams)) url.searchParams.set(k, v);
  return {
    url: url.toString(),
    nextUrl: { pathname, searchParams: url.searchParams },
    cookies: {
      get(name) {
        return name in cookies ? { name, value: cookies[name] } : undefined;
      },
    },
  };
}

function loadProxyModule() {
  const sourcePath = path.join(frontendRoot, "src", "proxy.ts");
  const source = fs.readFileSync(sourcePath, "utf8");
  const { outputText } = ts.transpileModule(source, {
    compilerOptions: {
      module: ts.ModuleKind.CommonJS,
      target: ts.ScriptTarget.ES2022,
      esModuleInterop: true,
    },
  });

  const fakeNextServer = {
    NextResponse: {
      next() {
        return { type: "next", location: null, deletedCookies: [] };
      },
      redirect(target) {
        const deletedCookies = [];
        return {
          type: "redirect",
          location: target instanceof URL ? target.toString() : String(target),
          deletedCookies,
          cookies: {
            delete(name) {
              deletedCookies.push(name);
            },
          },
        };
      },
    },
  };

  const fakeSafeRedirect = {
    sanitizeInternalRedirect(raw) {
      return raw && raw.startsWith("/") && !raw.startsWith("//") ? raw : null;
    },
  };

  const mod = { exports: {} };
  const fn = new Function("require", "module", "exports", outputText);
  fn(
    (id) => {
      if (id === "next/server") return fakeNextServer;
      if (id === "@/lib/auth/safe-redirect") return fakeSafeRedirect;
      throw new Error(`Unexpected import in proxy.ts: ${id}`);
    },
    mod,
    mod.exports,
  );
  return mod.exports.proxy;
}

const proxy = loadProxyModule();
const futureExp = Math.floor(Date.now() / 1000) + 3600;

test("V-SEC-01: fail-closed when JWT_SECRET_KEY is missing", async () => {
  const prev = process.env.JWT_SECRET_KEY;
  delete process.env.JWT_SECRET_KEY;
  try {
    const token = signHs256({ sub: "u1", role: "admin", type: "access", exp: futureExp });
    const res = await proxy(makeFakeRequest("/admin", { va_access_token: token }));
    assert.equal(res.type, "redirect");
    assert.match(res.location, /\/login\?redirect=%2Fadmin$/);
    assert.deepEqual(res.deletedCookies.sort(), ["va_access_token", "va_user_role"]);
  } finally {
    if (prev !== undefined) process.env.JWT_SECRET_KEY = prev;
  }
});

test("V-SEC-01: rejects alg=none and forged signatures", async () => {
  process.env.JWT_SECRET_KEY = SECRET;
  const algNone = `${b64url({ alg: "none", typ: "JWT" })}.${b64url({
    sub: "u1",
    role: "admin",
    type: "access",
    exp: futureExp,
  })}.`;
  const forged = signHs256(
    { sub: "u1", role: "admin", type: "access", exp: futureExp },
    "wrong-secret-0123456789abcdef0123456789abcdef",
  );

  for (const bad of [algNone, forged]) {
    const res = await proxy(makeFakeRequest("/dashboard", { va_access_token: bad }));
    assert.equal(res.type, "redirect");
    assert.match(res.location, /\/login\?redirect=%2Fdashboard$/);
  }
});

test("V-SEC-02: USER cannot access /admin even with spoofed va_user_role cookie", async () => {
  process.env.JWT_SECRET_KEY = SECRET;
  const token = signHs256({ sub: "u2", role: "user", type: "access", exp: futureExp });
  const res = await proxy(
    makeFakeRequest("/admin", { va_access_token: token, va_user_role: "admin" }),
  );
  assert.equal(res.type, "redirect");
  assert.match(res.location, /\/dashboard$/);
});

test("V-SEC-02: delegated finance manager allowed on /admin/financas, blocked on /admin/rh and /admin", async () => {
  process.env.JWT_SECRET_KEY = SECRET;
  const token = signHs256({
    sub: "u3",
    role: "user",
    type: "access",
    admin_depts: ["finance"],
    exp: futureExp,
  });

  const ok = await proxy(makeFakeRequest("/admin/financas", { va_access_token: token }));
  assert.equal(ok.type, "next");

  const deniedRh = await proxy(makeFakeRequest("/admin/rh", { va_access_token: token }));
  assert.equal(deniedRh.type, "redirect");
  assert.match(deniedRh.location, /\/dashboard$/);

  const deniedRoot = await proxy(makeFakeRequest("/admin", { va_access_token: token }));
  assert.equal(deniedRoot.type, "redirect");
  assert.match(deniedRoot.location, /\/dashboard$/);
});
