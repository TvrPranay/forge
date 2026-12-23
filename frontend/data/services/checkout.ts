"use client";
import { send } from "./session";
import type { Order } from "./registration";

type Success = { razorpay_order_id: string; razorpay_payment_id: string; razorpay_signature: string };
declare global {
  interface Window { Razorpay?: new (options: object) => { open: () => void } }
}

const load = () => new Promise<void>((resolve, reject) => {
  if (window.Razorpay) return resolve();
  const script = document.createElement("script");
  script.src = "https://checkout.razorpay.com/v1/checkout.js";
  script.onload = () => resolve();
  script.onerror = () => { script.remove(); reject(new Error("The payment window could not load.")); };
  document.body.append(script);
});

/** Opens the gateway. "confirmed" is returned only when the server has verified the payment. */
export async function pay(): Promise<"confirmed" | "pending" | "dismissed"> {
  const order = await send<Order>("/registration/checkout");
  await load();
  const result = await new Promise<Success | null>((resolve) => {
    new window.Razorpay!({
      key: order.key_id, order_id: order.order_id, amount: order.amount_paise, currency: order.currency,
      name: "FORGE 2027", description: "Team registration", prefill: { name: order.name, email: order.email, contact: order.phone },
      theme: { color: "#f46a1b" }, handler: resolve, modal: { ondismiss: () => resolve(null) },
    }).open();
  });
  if (!result) return "dismissed";
  const { status } = await send<{ status: "confirmed" | "pending" }>("/payments/verify", {
    order_id: result.razorpay_order_id, payment_id: result.razorpay_payment_id, signature: result.razorpay_signature,
  });
  return status;
}
