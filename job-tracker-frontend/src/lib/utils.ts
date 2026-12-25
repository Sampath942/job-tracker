import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

// Joins class names. When two of them conflict, the later one is kept.
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}
