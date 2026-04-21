import { cn } from "@/lib/utils";

interface BadgeProps {
  children: React.ReactNode;
  variant?: "deal" | "status" | "neutral";
  className?: string;
}

const badgeVariants = {
  deal: "bg-rose-50 text-rose-600 border border-rose-200",
  status: "bg-emerald-50 text-emerald-700 border border-emerald-200",
  neutral: "bg-slate-100 text-slate-700 border border-slate-200",
};

export function Badge({ children, variant = "neutral", className }: BadgeProps) {
  return (
    <span className={cn("inline-flex items-center rounded-full px-3 py-1 text-xs font-bold", badgeVariants[variant], className)}>
      {children}
    </span>
  );
}
