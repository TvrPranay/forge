"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";

type Faq = { id: string; question: string; answer: string };

/** Questions and answers laid out as a conversation. Tapping a question types out its reply. */
export function FaqChat({ faqs }: { faqs: Faq[] }) {
  const [open, setOpen] = useState<string[]>(() => faqs.slice(0, 2).map((f) => f.id));
  const [typing, setTyping] = useState("");
  const timer = useRef<ReturnType<typeof setTimeout>>(undefined);
  useEffect(() => () => clearTimeout(timer.current), []);

  const toggle = (id: string) => {
    const opening = !open.includes(id);
    setOpen(opening ? [...open, id] : open.filter((x) => x !== id));
    clearTimeout(timer.current);
    setTyping(opening && !window.matchMedia("(prefers-reduced-motion: reduce)").matches ? id : "");
    timer.current = setTimeout(() => setTyping(""), 650);
  };

  return (
    <div className="fb fb-faq js" data-chat="">
      <div className="fb-faqhead">
        <h1 className="fb-h">Got a question? <b>Just ask.</b></h1>
        <p>Pick a question and FORGE answers, like a chat.</p><hr />
        <p>Still stuck?<br /><Link href="/contact">Contact the organisers →</Link></p>
      </div>
      <div className="fb-thread">
        {faqs.map((f) => {
          const on = open.includes(f.id);
          return (
            <div key={f.id} className={`fb-turn${on ? " on" : ""}${typing === f.id ? " typing" : ""}`}>
              <button type="button" className="fb-q" aria-expanded={on} aria-controls={`q-${f.id}`} onClick={() => toggle(f.id)}><i aria-hidden="true" /><span>{f.question}</span></button>
              <div className="fb-a" id={`q-${f.id}`} aria-live="polite"><em aria-hidden="true">F</em><p>{f.answer}</p><u aria-hidden="true"><s /><s /><s /></u></div>
            </div>
          );
        })}
        {!faqs.length && <p className="fb-empty">Answers will be published soon.</p>}
      </div>
    </div>
  );
}
