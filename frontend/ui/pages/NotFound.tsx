import Link from "next/link";
import { EmptyState } from "@ui/components/common/States";

export default function NotFound() {
  return (
    <main className="safe-x mx-auto max-w-3xl py-16">
      <EmptyState title="Page not found">
        <Link className="text-orange underline" href="/">Back to FORGE 2027</Link>
      </EmptyState>
    </main>
  );
}
