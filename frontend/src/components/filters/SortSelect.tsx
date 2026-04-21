"use client";

import { useRouter, useSearchParams } from "next/navigation";

const SORT_OPTIONS = [
  { value: "-discount_percentage", label: "الأعلى خصماً" },
  { value: "price_current", label: "الأقل سعراً" },
  { value: "-price_current", label: "الأعلى سعراً" },
];

interface SortSelectProps {
  current: string;
  basePath: string;
}

export default function SortSelect({ current, basePath }: SortSelectProps) {
  const router = useRouter();
  const searchParams = useSearchParams();

  const handleChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const params = new URLSearchParams(searchParams.toString());
    params.set("sort", e.target.value);
    params.delete("page");
    router.push(`${basePath}?${params.toString()}`);
  };

  return (
    <select
      value={current}
      onChange={handleChange}
      className="text-sm border border-slate-200 rounded-md py-2 px-3 outline-none focus:border-primary bg-white"
    >
      {SORT_OPTIONS.map((opt) => (
        <option key={opt.value} value={opt.value}>
          {opt.label}
        </option>
      ))}
    </select>
  );
}
