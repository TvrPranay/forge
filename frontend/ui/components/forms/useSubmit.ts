"use client";
import { useState, type FormEvent } from "react";
import { ApiError } from "@data/api/errors";

export type Errors = Record<string, string>;

/** Flattens the API's validation details into one message per field. */
export function fieldErrors(error: unknown, prefix = ""): Errors {
  const out: Errors = {};
  const walk = (value: unknown, path: string) => {
    if (typeof value === "string") out[path || "form"] ??= value;
    else if (Array.isArray(value)) value.forEach((v, i) => walk(v, typeof v === "string" ? path : `${path}.${i}`));
    else if (value && typeof value === "object") Object.entries(value).forEach(([k, v]) => walk(v, path ? `${path}.${k}` : k));
  };
  if (error instanceof ApiError) {
    if (error.details) walk(error.details, prefix);
    else out.form = error.message;
  } else out.form = "Something went wrong. Try again.";
  return out;
}

export function useSubmit(action: (data: Record<string, string>) => Promise<void>) {
  const [errors, setErrors] = useState<Errors>({});
  const [busy, setBusy] = useState(false);
  const run = async (data: Record<string, string> = {}) => {
    if (busy) return;
    setBusy(true);
    setErrors({});
    try {
      await action(data);
    } catch (e) {
      setErrors(fieldErrors(e));
    } finally {
      setBusy(false);
    }
  };
  const onSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    return run(Object.fromEntries(new FormData(event.currentTarget)) as Record<string, string>);
  };
  return { onSubmit, run, errors, busy };
}
