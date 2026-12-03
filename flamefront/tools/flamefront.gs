/**
 * THE FLAME FRONT · email delivery (Google Apps Script, project "Flame Front")
 *
 * Issues are published openly on aayontar.github.io/flamefront/. This script only emails them.
 *  1. Every morning (tick, 09:00 Istanbul) it reads flamefront/issues.json from the site.
 *  2. For a new issue it emails ONLY the owner a preview with an "Approve and send" button.
 *  3. After the click every member (tab "Members" of the sign-up sheet) gets a short email:
 *     headline, summary, link to the issue, the positions, and the code file attached.
 *     Gmail allows about 100 recipients a day; the rest go out on the next mornings.
 *  4. Every email has a one-click unsubscribe link (no email address inside the link).
 * Run setup() once by hand; then deploy as a web app (Execute as: me, Who has access: anyone).
 */

const P = PropertiesService.getScriptProperties();
const prop = k => P.getProperty(k);
const SITE = 'https://aayontar.github.io/flamefront/';

/* ---------- one-time setup ---------- */
function setup() {
  const defaults = {
    MEMBERS_SHEET_ID: '1yUA-hwRLUvaKme0sO2tcOWMHtFg1d-bNtDtpXpwbMm8',  // "Flame Front data"
    MEMBERS_TAB: 'Members',
    OWNER_EMAIL: 'alperyontar17@gmail.com'
  };
  Object.keys(defaults).forEach(k => { if (!prop(k)) P.setProperty(k, defaults[k]); });
  if (!prop('SECRET')) P.setProperty('SECRET', Utilities.getUuid() + Utilities.getUuid());
  if (!prop('STORE_ID')) {
    const ss = SpreadsheetApp.create('Flame Front store (do not edit by hand)');
    ss.getSheets()[0].setName('issues').appendRow(['number', 'date', 'headline', 'status', 'found', 'approved', 'sent']);
    ss.insertSheet('queue').appendRow(['email', 'number']);
    ss.insertSheet('unsub').appendRow(['email', 'when']);
    ss.insertSheet('log').appendRow(['when', 'what']);
    P.setProperty('STORE_ID', ss.getId());
  }
  ScriptApp.getProjectTriggers().forEach(t => ScriptApp.deleteTrigger(t));
  ScriptApp.newTrigger('tick').timeBased().everyDays(1).atHour(9).create();
  const n = members_().length, list = siteIssues_().length;
  log_('setup done; members: ' + n + ', issues on site: ' + list);
  return 'ok: members ' + n + ', issues on site ' + list;
}

/* ---------- helpers ---------- */
function store_(name) { return SpreadsheetApp.openById(prop('STORE_ID')).getSheetByName(name); }
function log_(what) { store_('log').appendRow([new Date(), what]); }
function sign_(text) {
  const raw = Utilities.computeHmacSha256Signature(text, prop('SECRET'));
  return Utilities.base64EncodeWebSafe(raw).replace(/=+$/, '').slice(0, 24);
}
function norm_(e) { return String(e || '').trim().toLowerCase(); }
function esc_(t) { return String(t).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }

function members_() {
  // every address in the Members tab; an unsubscribe counts only until the person signs up again
  const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  const asDate = c => (c instanceof Date) ? c
    : (typeof c === 'string' && /^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}/.test(c) ? new Date(c) : null);
  const joined = {};   // email -> latest sign-up time found in its rows (or 0 when the row has no date)
  const book = SpreadsheetApp.openById(prop('MEMBERS_SHEET_ID'));
  const tab = book.getSheetByName(prop('MEMBERS_TAB') || 'Members');
  if (!tab) throw new Error('Members tab not found');
  tab.getDataRange().getValues().forEach(r => {
    let email = null, when = 0;
    r.forEach(c => {
      const d = asDate(c);
      if (d && !isNaN(d)) { if (d.getTime() > when) when = d.getTime(); return; }
      const e = norm_(c); if (re.test(e)) email = e;
    });
    if (email && (joined[email] === undefined || when > joined[email])) joined[email] = when;
  });
  const left = {};     // email -> latest unsubscribe time
  store_('unsub').getDataRange().getValues().slice(1).forEach(r => {
    const e = norm_(r[0]), t = asDate(r[1]) ? asDate(r[1]).getTime() : 0;
    if (e && (left[e] === undefined || t > left[e])) left[e] = t;
  });
  return Object.keys(joined).filter(e => left[e] === undefined || joined[e] > left[e]);
}
function memberId_(email) { return sign_('id:' + norm_(email)); }
function memberById_(u) { return u ? members_().filter(e => memberId_(e) === u)[0] : undefined; }

function siteIssues_() {
  const r = UrlFetchApp.fetch(SITE + 'issues.json?t=' + Date.now(), { muteHttpExceptions: true });
  if (r.getResponseCode() !== 200) throw new Error('issues.json ' + r.getResponseCode());
  return JSON.parse(r.getContentText()).issues;
}
function issueRows_() {
  return store_('issues').getDataRange().getValues().slice(1)
    .map((r, i) => ({ row: i + 2, number: Number(r[0]), status: r[3] }));
}

/* ---------- daily job ---------- */
function tick() {
  checkNewIssues_();
  processQueue_();
}

function checkNewIssues_() {
  const known = {};
  issueRows_().forEach(r => known[r.number] = 1);
  siteIssues_().forEach(i => {
    if (known[i.number]) return;
    store_('issues').appendRow([i.number, i.date, i.headline, 'draft', new Date(), '', '']);
    sendPreview_(i);
  });
}

function sendPreview_(i) {
  const approve = ScriptApp.getService().getUrl() + '?action=approve&n=' + i.number + '&k=' + sign_('approve:' + i.number);
  MailApp.sendEmail({
    to: prop('OWNER_EMAIL'),
    subject: 'Flame Front No. ' + i.number + ' is on the site: approve the email to members?',
    htmlBody: '<p><b>The Flame Front No. ' + i.number + '</b> is online: <a href="' + i.url + '">' + i.url + '</a></p>' +
      '<p>Read it there. Members (' + members_().length + ') have not been emailed yet.</p>' +
      '<p><a href="' + approve + '" style="background:#d7261e;color:#fff;padding:10px 16px;text-decoration:none;font-weight:bold">Approve and send to members</a></p>' +
      '<p>To change something first, ask in the Claude chat; the page is updated and you approve afterwards.</p>' +
      '<hr>' + issueBody_(i, '#')
  });
  log_('preview sent for ' + i.number);
}

function approve_(n) {
  const row = issueRows_().filter(r => r.number === n)[0];
  if (!row) return 'Issue ' + n + ' is not known yet.';
  if (row.status !== 'draft') return 'Issue ' + n + ' was already approved.';
  const sh = store_('issues');
  sh.getRange(row.row, 4).setValue('approved');
  sh.getRange(row.row, 6).setValue(new Date());
  const q = store_('queue');
  members_().forEach(e => q.appendRow([e, n]));
  const sent = processQueue_();
  return 'Issue ' + n + ' approved. Sent now: ' + sent + '. Waiting (goes out on the next mornings): ' + Math.max(0, q.getLastRow() - 1) + '.';
}

function processQueue_() {
  const q = store_('queue');
  const rows = q.getDataRange().getValues().slice(1).filter(r => r[0]);
  if (!rows.length) return 0;
  const issues = {};
  siteIssues_().forEach(i => issues[i.number] = i);
  const codes = {};
  let budget = MailApp.getRemainingDailyQuota() - 3, sent = 0, done = 0;
  for (let k = 0; k < rows.length && budget > 0; k++) {
    const email = rows[k][0], n = Number(rows[k][1]), i = issues[n];
    try {
      if (!i) throw new Error('issue ' + n + ' not on the site');
      if (!codes[n]) codes[n] = UrlFetchApp.fetch(i.code.url).getBlob().setName(i.code.file);
      const unsub = ScriptApp.getService().getUrl() + '?action=unsub&u=' + memberId_(email);
      MailApp.sendEmail({
        to: email, name: 'The Flame Front',
        subject: 'The Flame Front No. ' + n + ': ' + i.headline,
        htmlBody: issueBody_(i, unsub), attachments: [codes[n]]
      });
      sent++;
    } catch (err) { log_('send failed for one address: ' + err); }
    budget--; done++;
  }
  if (done && done === rows.length) q.getRange(2, 1, Math.max(1, q.getLastRow() - 1), 2).clearContent();
  else if (done) q.deleteRows(2, done);
  const left = q.getDataRange().getValues().slice(1).filter(r => r[0]).map(x => Number(x[1]));
  const sh = store_('issues');
  issueRows_().forEach(r => {
    if (r.status === 'approved' && left.indexOf(r.number) < 0) { sh.getRange(r.row, 4).setValue('sent'); sh.getRange(r.row, 7).setValue(new Date()); }
  });
  log_('queue: sent ' + sent + ', left ' + left.length);
  return sent;
}

function issueBody_(i, unsub) {
  const pos = i.positions.map(p => '<li><b>' + esc_(p.level) + '</b> · <a href="' + esc_(p.url) + '">' + esc_(p.title) + '</a> · ' +
    esc_(p.host) + ', ' + esc_(p.country) + ' · deadline ' + esc_(p.deadline) + '</li>').join('');
  return '<div style="font-family:Georgia,serif;max-width:620px">' +
    '<div style="background:#d7261e;color:#fff;font:900 34px Arial Narrow,Arial,sans-serif;padding:8px 14px;text-transform:uppercase">The Flame Front</div>' +
    '<p style="font:bold 13px Arial,sans-serif;letter-spacing:.08em;text-transform:uppercase">No. ' + i.number + ' · ' + esc_(i.date) + ' · ' + esc_(i.kicker) + '</p>' +
    '<h1 style="font:900 30px Arial Narrow,Arial,sans-serif;text-transform:uppercase;margin:6px 0">' + esc_(i.headline) + '</h1>' +
    '<p style="font-size:17px">' + esc_(i.standfirst) + '</p>' +
    '<p><a href="' + i.url + '" style="background:#111;color:#fff;padding:10px 16px;text-decoration:none;font-weight:bold">Read the full issue</a></p>' +
    '<p><b>Code of the fortnight:</b> ' + esc_(i.code.title) + ' (attached: ' + esc_(i.code.file) + '). ' + esc_(i.code.result) + '</p>' +
    '<p><b>Transfer window</b></p><ul>' + pos + '</ul>' +
    '<p style="font-size:12px;color:#666">You get this because you joined the Flame Front at aayontar.github.io. ' +
    '<a href="' + unsub + '">Unsubscribe</a></p></div>';
}

/* ---------- web endpoints (approve, unsubscribe) ---------- */
function page_(t) { return HtmlService.createHtmlOutput('<div style="font:18px Georgia,serif;max-width:560px;margin:60px auto">' + t + '</div>'); }

function doGet(e) {
  const a = e.parameter.action, n = Number(e.parameter.n);
  if (a === 'approve') {
    if (e.parameter.k !== sign_('approve:' + n)) return page_('Link not valid.');
    return page_(approve_(n));
  }
  if (a === 'unsub') {
    const who = memberById_(e.parameter.u);
    if (!who) return page_('This address is already unsubscribed, or the link is not valid.');
    store_('unsub').appendRow([who, new Date()]);
    return page_('You will not receive The Flame Front by email any more. You can join again at any time.');
  }
  return page_('The Flame Front: <a href="' + SITE + '">' + SITE + '</a>');
}
