import { NextRequest, NextResponse } from "next/server";
import { AuthUser } from "@/types/api";

function decodeJwt<T>(token: string): T | null {
  try {
    const payload = token.split(".")[1];
    const normalized = payload.replace(/-/g, "+").replace(/_/g, "/");
    // Pad base64 to a multiple of 4
    const padded = normalized + "==".slice(0, (4 - (normalized.length % 4)) % 4);
    const decoded = Buffer.from(padded, "base64").toString("utf-8");
    return JSON.parse(decoded) as T;
  } catch {
    return null;
  }
}

export async function GET(req: NextRequest) {
  const access = req.cookies.get("dlild_access")?.value;
  if (!access) {
    return NextResponse.json({ detail: "غير مصرح." }, { status: 401 });
  }

  const payload = decodeJwt<{ user_id?: number; email?: string; username?: string; exp?: number }>(access);
  if (!payload) {
    return NextResponse.json({ detail: "رمز غير صالح." }, { status: 401 });
  }

  // Check expiry
  if (payload.exp && payload.exp * 1000 < Date.now()) {
    return NextResponse.json({ detail: "انتهت صلاحية الجلسة." }, { status: 401 });
  }

  const user: AuthUser = {
    id: payload.user_id ?? null,
    email: payload.email ?? null,
    username: payload.username ?? payload.email?.split("@")[0] ?? null,
  };

  return NextResponse.json(user, { status: 200 });
}
