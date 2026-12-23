"use client";
import { useId, useState, type InputHTMLAttributes } from "react";

type Props = InputHTMLAttributes<HTMLInputElement> & { label: string; no?: string; error?: string };

/** Numbered, ruled input from the approved sign-in reference. */
export function LineField({ label, no, error, type = "text", ...props }: Props) {
  const id = useId();
  const [shown, setShown] = useState(false);
  const password = type === "password";
  return (
    <div className="fx-field" data-invalid={error ? "" : undefined}>
      <label htmlFor={id}>{no && <><i /> {no} {"// "}</>}{label}</label>
      <span className="fx-input">
        <input id={id} type={password && shown ? "text" : type} aria-invalid={!!error} aria-describedby={error ? `${id}-e` : undefined} {...props} />
        {password && <button type="button" onClick={() => setShown(!shown)} aria-pressed={shown}>{shown ? "Hide" : "Show"}</button>}
      </span>
      {error && <p id={`${id}-e`} role="alert" className="fx-error">{error}</p>}
    </div>
  );
}
