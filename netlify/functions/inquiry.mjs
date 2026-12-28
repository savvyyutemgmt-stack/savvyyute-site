// Receives the contact form and emails it to Savvy Yute through Resend.
// The key lives in Netlify as RESEND_API_KEY and is never sent to the browser.
const TYPES = ['an artist', 'a label', 'a brand', 'other'];
const reply = (status, body) => new Response(JSON.stringify(body), { status, headers: { 'content-type': 'application/json', 'cache-control': 'no-store' } });
const clean = (v, max) => String(v ?? '').replace(/\s+/g, ' ').trim().slice(0, max);

export default async (req) => {
  if (req.method !== 'POST') return reply(405, { error: 'method' });
  let d;
  try { d = JSON.parse((await req.text()).slice(0, 5000)); } catch { return reply(400, { error: 'format' }); }
  if (!d || typeof d !== 'object') return reply(400, { error: 'format' });
  if (d.website) return reply(200, { ok: true }); // hidden field: only bots fill it in

  const type = TYPES.includes(d.type) ? d.type : 'other';
  const what = clean(d.what, 80);
  const email = clean(d.email, 200);
  const needs = (Array.isArray(d.needs) ? d.needs : []).slice(0, 12).map((x) => clean(x, 60)).filter(Boolean);
  if (!what || !/^[^\s@<>,;]+@[^\s@<>,;]+\.[^\s@<>,;]+$/.test(email)) return reply(400, { error: 'fields' });

  const key = Netlify.env.get('RESEND_API_KEY');
  if (!key) { console.error('RESEND_API_KEY is not set'); return reply(503, { error: 'setup' }); }

  const who = type === 'other' ? '' : `${type}, `;
  const text = [
    'New project inquiry from savvyyute.com', '',
    `From: ${type === 'other' ? 'not specified' : type}`,
    `Working on: ${what}`,
    `Email: ${email}`, '',
    needs.length ? `What they need:\n${needs.map((x) => `- ${x}`).join('\n')}` : 'What they need: nothing picked', '',
    'Press reply to answer them directly.',
  ].join('\n');

  try {
    const r = await fetch('https://api.resend.com/emails', {
      method: 'POST',
      headers: { authorization: `Bearer ${key}`, 'content-type': 'application/json' },
      body: JSON.stringify({
        from: Netlify.env.get('INQUIRY_FROM') || 'Savvy Yute website <onboarding@resend.dev>',
        to: [Netlify.env.get('INQUIRY_TO') || 'savvyyutemgmt@gmail.com'],
        reply_to: email,
        subject: `Inquiry: ${who}${what}`,
        text,
      }),
    });
    if (!r.ok) { console.error('Resend refused the email', r.status, await r.text()); return reply(502, { error: 'send' }); }
  } catch (e) { console.error('Could not reach Resend', e); return reply(502, { error: 'send' }); }
  return reply(200, { ok: true });
};

export const config = { path: '/api/inquiry', rateLimit: { windowSize: 60, windowLimit: 5, aggregateBy: ['ip', 'domain'] } };
