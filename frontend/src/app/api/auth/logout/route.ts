import { NextResponse } from "next/server";

export async function POST() {
  const res = NextResponse.json({ ok: true }, { status: 200 });
  res.cookies.delete("dlild_access");
  res.cookies.delete("dlild_refresh");
  return res;
}
