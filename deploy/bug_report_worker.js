/**
 * deploy/bug_report_worker.js — Zero-Secret Bug Report Intake Relay (MIT License)
 *
 * Deploy once on Cloudflare Workers (free tier) with Email Routing enabled so users
 * of your AVS / ArVOS fork can click "Send Report Now" and deliver secret-scrubbed
 * FK-TKT-* bug reports straight to your inbox with ZERO SMTP passwords in your repo.
 *
 * Setup (3 minutes):
 *   1. Cloudflare Dashboard -> Email Routing -> Verify your inbox (e.g. enzeeeru@proton.me).
 *   2. Create a Worker, bind an Email Sending binding named `REPORT_EMAIL` targeting
 *      your verified address, and paste this script.
 *   3. Paste the Worker URL into `BUG_REPORT_RELAY_URL` inside `fieldkit/project_meta.py`.
 */

const MAX_BODY_BYTES = 32768;

export default {
  async fetch(request, env) {
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: { "Allow": "POST, OPTIONS" } });
    }
    if (request.method !== "POST") {
      return Response.json({ ok: false, error: "Method not allowed" }, { status: 405 });
    }

    const raw = await request.text();
    if (!raw || raw.length > MAX_BODY_BYTES) {
      return Response.json({ ok: false, error: "Payload empty or exceeds 32 KB limit." }, { status: 413 });
    }

    let data;
    try {
      data = JSON.parse(raw);
    } catch (_) {
      return Response.json({ ok: false, error: "Invalid JSON payload." }, { status: 400 });
    }

    const ticketId = String(data.ticket_id || "FK-TKT-UNKNOWN").slice(0, 48);
    const category = String(data.category || "general_bug").slice(0, 48);
    const target = String(data.target_component || "unspecified").slice(0, 96);
    const bundleText = String(data.bundle_text || "").slice(0, 24000);
    if (!bundleText.trim()) {
      return Response.json({ ok: false, error: "Missing scrubbed bundle_text." }, { status: 400 });
    }

    const fromAddr = env.FROM_ADDRESS || "avs-reports@example.invalid";
    const toAddr = env.TO_ADDRESS || "enzeeeru@proton.me";
    const subject = `[AVS Bug Report] [${category}] ${ticketId} (${target})`;

    // RFC 5322 plain-text message forwarded via Cloudflare Email Routing binding
    const rawMime = [
      `From: AetherVault Bug Reporter <${fromAddr}>`,
      `To: <${toAddr}>`,
      `Subject: ${subject.replace(/[\r\n]+/g, " ")}`,
      "Content-Type: text/plain; charset=utf-8",
      "",
      bundleText,
    ].join("\r\n");

    if (env.REPORT_EMAIL && typeof env.REPORT_EMAIL.send === "function") {
      const { EmailMessage } = await import("cloudflare:email");
      const msg = new EmailMessage(fromAddr, toAddr, rawMime);
      await env.REPORT_EMAIL.send(msg);
      return Response.json({ ok: true, ticket_id: ticketId, delivered: true });
    }

    return Response.json({ ok: false, error: "Worker REPORT_EMAIL binding not configured." }, { status: 503 });
  },
};
