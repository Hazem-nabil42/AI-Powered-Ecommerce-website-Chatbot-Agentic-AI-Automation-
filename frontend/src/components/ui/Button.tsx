"use client";

import Link from "next/link";
import { forwardRef } from "react";
import { cn } from "@/lib/utils";

type ButtonVariant = "primary" | "secondary" | "ghost" | "cta";
type ButtonSize = "sm" | "md" | "lg";

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  asChild?: boolean;
  href?: string;
}

const variants: Record<ButtonVariant, string> = {
  primary: "bg-primary text-white shadow-lift hover:bg-[#005fbb]",
  secondary: "border border-line bg-white text-ink hover:border-primary/40 hover:text-primary",
  ghost: "text-slate-700 hover:bg-slate-100",
  cta: "bg-gradient-cta text-white shadow-soft hover:opacity-95",
};

const sizes: Record<ButtonSize, string> = {
  sm: "h-10 px-4 text-sm",
  md: "h-11 px-5 text-sm md:text-base",
  lg: "h-12 px-6 text-base",
};

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { className, variant = "primary", size = "md", asChild = false, href, children, ...props },
  ref,
) {
  const classes = cn(
    "focus-ring inline-flex items-center justify-center gap-2 rounded-button font-semibold transition",
    variants[variant],
    sizes[size],
    className,
  );

  if (asChild && href) {
    return (
      <Link href={href} className={classes}>
        {children}
      </Link>
    );
  }

  return (
    <button ref={ref} className={classes} {...props}>
      {children}
    </button>
  );
});
