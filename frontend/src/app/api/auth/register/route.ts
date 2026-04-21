import { NextRequest, NextResponse } from "next/server";

const DJANGO_API = process.env.DJANGO_API_URL || "http://localhost:8000";
const SECURE = process.env.NODE_ENV === "production";
const SAME_SITE = "lax" as const;
const PATH = "/";

const ACCESS_MAX_AGE = 60 * 5;
const REFRESH_MAX_AGE = 60 * 60 * 24;

export async function POST(req: NextRequest) {
  let body: unknown;
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ detail: "طلب غير صالح." }, { status: 400 });
  }

  const upstream = await fetch(`${DJANGO_API}/api/v1/auth/register/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });

  const data = await upstream.json();

  if (!upstream.ok) {
    return NextResponse.json(data, { status: upstream.status });
  }

  const { access, refresh } = data as { access: string; refresh: string };

  const res = NextResponse.json({ ok: true }, { status: 201 });
  res.cookies.set("dlild_access", access, {
    httpOnly: false,
    secure: SECURE,
    sameSite: SAME_SITE,
    path: PATH,
    maxAge: ACCESS_MAX_AGE,
  });
  res.cookies.set("dlild_refresh", refresh, {
    httpOnly: true,
    secure: SECURE,
    sameSite: SAME_SITE,
    path: PATH,
    maxAge: REFRESH_MAX_AGE,
  });
  return res;
}
