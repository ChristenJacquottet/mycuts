import { ArrowUpRight } from "@phosphor-icons/react";
import type { ReactNode } from "react";

type Props = { href: string; children: ReactNode; className?: string };

export default function ExternalLink({ href, children, className }: Props) {
  return (
    <a href={href} className={className} target="_blank" rel="noopener noreferrer">
      {children}
      <ArrowUpRight size={17} />
    </a>
  );
}
