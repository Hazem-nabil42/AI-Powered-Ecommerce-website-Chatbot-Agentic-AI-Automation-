import { NextRequest, NextResponse } from "next/server";

const DJANGO_API = process.env.DJANGO_API_URL || "http://localhost:8000";
const SECURE = process.env.NODE_ENV === "production";
const SAME_SITE = "lax" as const;
const PATH = "/";

const ACCESS_MAX_AGE = 60 * 5;

export async function POST(req: NextRequest) {
  const refresh = req.cookies.get("dlild_refresh")?.value;
  if (!refresh) {
    return NextResponse.json({ detail: "لا توجد جلسة نشطة." }, { status: 401 });
  }

  const upstream = await fetch(`${DJANGO_API}/api/v1/auth/token/refresh/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh }),
  });

  const data = await upstream.json();

  if (!upstream.ok) {
    const res = NextResponse.json(data, { status: upstream.status });
    res.cookies.delete("dlild_access");
    res.cookies.delete("dlild_refresh");
    return res;
  }

  const { access } = data as { access: string };

  const res = NextResponse.json({ ok: true }, { status: 200 });
  res.cookies.set("dlild_access", access, {
    httpOnly: false,
    secure: SECURE,
    sameSite: SAME_SITE,
    path: PATH,
    maxAge: ACCESS_MAX_AGE,
  });
  return res;
}
