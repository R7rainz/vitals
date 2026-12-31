/// The few kinds of text the page has.
import type { ReactNode } from "react"
import { cn } from "cn"

/// Words with their commands and keys, which stand between `.
export const Said = ({ children }: { children: string }) => children.split("`").map((part, i) => (i % 2 ? <code key={i} className="font-mono text-[.9em] font-medium text-mint">{part}</code> : part))
export const Title = ({ children }: { children: string }) => <h2 className="title">{children}</h2>
export const Text = ({ children, className }: { children: string; className?: string }) => <p className={cn("max-w-[36em] text-[17px] leading-[1.5] text-pretty md:text-[18px]", className)}><Said>{children}</Said></p>
export const Small = ({ children, className }: { children: ReactNode; className?: string }) => <p className={cn("max-w-[44em] text-[15px] leading-[1.5] text-(--quiet)", className)}>{children}</p>
