import { NextRequest } from "next/server";

const getBackendBase = () =>
  (process.env.BACKEND_INTERNAL_URL || "http://127.0.0.1:8000").replace(/\/$/, "");

async function proxyRequest(
  req: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  const { path } = await context.params;
  const targetUrl = `${getBackendBase()}/api/v1/${path.join("/")}${req.nextUrl.search}`;

  const headers = new Headers();
  const forwardNames = [
    "accept",
    "content-type",
    "cookie",
    "origin",
    "referer",
    "x-csrf-token",
    "x-request-id",
  ];
  for (const name of forwardNames) {
    const val = req.headers.get(name);
    if (val) headers.set(name, val);
  }

  const hasBody = !["GET", "HEAD"].includes(req.method);
  const body = hasBody ? await req.arrayBuffer() : undefined;

  const upstream = await fetch(targetUrl, {
    method: req.method,
    headers,
    body,
    redirect: "manual",
  });

  const respHeaders = new Headers();
  const passHeaders = [
    "content-type",
    "content-disposition",
    "cache-control",
    "x-request-id",
  ];
  for (const name of passHeaders) {
    const val = upstream.headers.get(name);
    if (val) respHeaders.set(name, val);
  }
  const setCookies =
    typeof upstream.headers.getSetCookie === "function"
      ? upstream.headers.getSetCookie()
      : [];
  for (const cookie of setCookies) {
    respHeaders.append("set-cookie", cookie);
  }

  return new Response(upstream.body, {
    status: upstream.status,
    headers: respHeaders,
  });
}

export const GET = proxyRequest;
export const POST = proxyRequest;
export const PUT = proxyRequest;
export const PATCH = proxyRequest;
export const DELETE = proxyRequest;
export const OPTIONS = proxyRequest;
