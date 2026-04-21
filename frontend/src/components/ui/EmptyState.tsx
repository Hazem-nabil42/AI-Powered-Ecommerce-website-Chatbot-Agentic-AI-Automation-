import { Button } from "@/components/ui/Button";

interface EmptyStateProps {
  title: string;
  description: string;
  actionLabel?: string;
  actionHref?: string;
}

export function EmptyState({ title, description, actionLabel, actionHref }: EmptyStateProps) {
  return (
    <div className="panel surface-glow flex flex-col items-center gap-4 p-8 text-center md:p-12">
      <div className="flex h-16 w-16 items-center justify-center rounded-full bg-primary/10 text-2xl">%</div>
      <div className="space-y-2">
        <h3 className="text-xl font-bold text-ink">{title}</h3>
        <p className="mx-auto max-w-xl text-sm leading-7 text-slate-600">{description}</p>
      </div>
      {actionLabel && actionHref ? (
        <Button asChild href={actionHref} variant="secondary">
          {actionLabel}
        </Button>
      ) : null}
    </div>
  );
}
