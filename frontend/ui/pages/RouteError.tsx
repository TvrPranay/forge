"use client";
import { Button } from "@ui/components/common/Button";
import { ErrorState } from "@ui/components/common/States";

export default function RouteError({ reset }: { error: Error; reset: () => void }) {
  return (
    <main className="safe-x mx-auto max-w-3xl py-16">
      <ErrorState title="Something went wrong" message="Please try again." action={<Button onClick={reset}>Try again</Button>} />
    </main>
  );
}
