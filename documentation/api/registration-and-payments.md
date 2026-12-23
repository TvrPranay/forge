# Registration and payments

`GET/PUT /api/v1/registration` (leader draft) → `POST /registration/checkout` (server creates the
Razorpay order) → `POST /payments/verify` (signature + gateway lookup) and/or
`POST /payments/webhook`. Either path confirms once; repeats are ignored.

On confirmation: team ID, registration reference, participant IDs, random QR tokens, individual
accounts, activation emails and an audit entry. Fee = confirmed `fee_inr` × team size, computed and
snapshotted on the server.

## Go live
1. Set `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`.
2. In Razorpay, add webhook `https://<site>/api/v1/payments/webhook` for `payment.captured`,
   `payment.failed`, `refund.processed`, and enable automatic capture.
3. Run a test-mode payment and refund end to end. **This has not been done.**
4. Set SMTP variables; without them nobody receives verification or activation links.
5. Publish privacy, terms and refund pages, then set *Registration open* to `true` in `/admin`.

## Manual handling
- Audit action `payment.needs_review`: money arrived on a superseded or duplicate order; refund it.
- Partial refunds are not applied automatically.
- Editing a team after checkout cancels the open order.
- Confirmed teams cannot be edited except college, course and year by the leader.
