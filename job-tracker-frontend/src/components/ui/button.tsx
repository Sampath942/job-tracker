import { cn } from "@/lib/utils";

export function Button({ className, ...props }: React.ComponentProps<"button">) {
  return (
    <button
      className={cn("rounded-md bg-zinc-900 px-4 py-2 text-white hover:bg-zinc-700", className)}
      {...props}
    />
  );
}
