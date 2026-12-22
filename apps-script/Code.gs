/**
 * TopSheetz Bench: Shopify booking sync.
 * Runs inside the TopSheetz Google account every 15 minutes. It reads new and updated Shopify orders
 * (read-only), and adds each booking's customer (name, email, phone) and appointment (date, time,
 * location) to the app's Google Drive sync file, so every signed-in device sees it on its next sync.
 *
 * The Shopify client secret is kept only in this project's Script properties (SHOPIFY_CLIENT_SECRET).
 * It is never stored in the app or on GitHub.
 *
 * One-time setup: add the secret under Project Settings > Script properties, then run `install`.
 */
const SHOP = 'e7153b-dd';                                   // the store's myshopify.com name
const CLIENT_ID = 'ad913b8349cec7b8db7192ba36fc6b02';      // TopSheetz Bench Sync app (public identifier)
const API_VERSION = '2026-10';
const SYNC_FILE = 'topsheetz-bench-sync.json';
const TZ = 'America/Toronto';
const FIRST_RUN_DAYS = 120;                                 // how far back the first run looks

/** Run once: checks the setup, runs a first sync and schedules it every 15 minutes. */
function install() {
  getToken_();                                              // fails early with a clear message if the secret is missing
  ScriptApp.getProjectTriggers().filter(t => t.getHandlerFunction() === 'syncBookings').forEach(t => ScriptApp.deleteTrigger(t));
  ScriptApp.newTrigger('syncBookings').timeBased().everyMinutes(15).create();
  syncBookings();
  Logger.log('Installed. ' + (PropertiesService.getScriptProperties().getProperty('LAST_RESULT') || ''));
}

/** Stops the schedule. */
function uninstall() {
  ScriptApp.getProjectTriggers().forEach(t => ScriptApp.deleteTrigger(t));
  Logger.log('Schedule removed.');
}

/** Runs every 15 minutes. */
function syncBookings() {
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(20000)) return;
  try {
    const props = PropertiesService.getScriptProperties();
    if (props.getProperty('SCHEMA') !== '2') { props.deleteProperty('SINCE'); props.setProperty('SCHEMA', '2'); }   // re-read recent orders once to pick up order links
    const since = props.getProperty('SINCE') || new Date(Date.now() - FIRST_RUN_DAYS * 864e5).toISOString();
    const startedAt = new Date(Date.now() - 60000).toISOString();   // small overlap so nothing slips between runs

    const orders = fetchOrders_(since);
    if (!orders.length) { props.setProperty('SINCE', startedAt); props.setProperty('LAST_RESULT', stamp_() + ': no new orders'); return; }

    const file = findSyncFile_();
    if (!file) { props.setProperty('LAST_RESULT', stamp_() + ': sync file not found. Sign in to sync in TopSheetz Bench first.'); return; }
    const db = JSON.parse(file.getBlob().getDataAsString() || '{}');
    if (db.app && db.app !== 'topsheetz-bench') throw new Error('Unexpected sync file contents.');

    const r = mergeOrders(db, orders, Date.now());
    if (r.changed) {
      db.app = 'topsheetz-bench'; db.v = db.v || 1; db.synced = new Date().toISOString();
      file.setContent(JSON.stringify(db));
    }
    props.setProperty('SINCE', startedAt);
    props.setProperty('LAST_RESULT', stamp_() + ': ' + orders.length + ' orders checked, ' + r.added + ' customers added, ' + r.updated + ' updated, ' + r.appts + ' bookings');
  } finally {
    lock.releaseLock();
  }
}

/* ---------- merge (kept free of Google services so it can be tested on its own) ---------- */

function mergeOrders(db, orders, now) {
  db.customers = db.customers || [];
  db.tomb = db.tomb || {}; db.tomb.customers = db.tomb.customers || {};
  let added = 0, updated = 0, appts = 0, changed = false;
  orders.forEach(o => {
    const sc = o.customer; if (!sc) return;
    const sid = String(sc.id || '').split('/').pop();
    const email = ((sc.defaultEmailAddress && sc.defaultEmailAddress.emailAddress) || '').toLowerCase();
    const name = (sc.displayName || [sc.firstName, sc.lastName].filter(Boolean).join(' ') || email || 'Shopify customer').trim();
    const phone = formatPhone_((sc.defaultPhoneNumber && sc.defaultPhoneNumber.phoneNumber) || '');
    const entry = orderEntry_(o);
    if (entry.appt) appts++;

    // Families can share an email: the name decides, and an email alone only counts when one customer has it.
    const sameName = x => (x.name || '').trim().toLowerCase() === name.toLowerCase();
    const byEmail = email ? db.customers.filter(x => (x.email || '').toLowerCase() === email) : [];
    let c = db.customers.find(x => sid && String(x.shopifyId || '') === sid)
         || byEmail.find(sameName)
         || (byEmail.length === 1 && !byEmail[0].shopifyId ? byEmail[0] : null)
         || (!email ? db.customers.find(sameName) : null);

    if (!c) {
      if (!entry.appt && !entry.tuning) return;            // only bookings and tuning orders create new customers
      let id = 'shopify-' + sid;
      // Deleted in the app: stays deleted unless they order again afterwards.
      const gone = Object.keys(db.tomb.customers).filter(k => k === id || k.indexOf(id + '-') === 0).map(k => db.tomb.customers[k]);
      if (gone.length && !(Date.parse(o.createdAt) > Math.max.apply(null, gone))) return;
      if (db.tomb.customers[id] || db.customers.some(x => x.id === id)) id += '-' + now;
      c = { id, shopifyId: sid, name, email, phone, notes: '', skier: {}, services: [], orders: [], updatedAt: now };
      db.customers.push(c); added++; changed = true;
    } else {
      // fill gaps only; settings entered in the app are never touched
      let touched = false;
      if (!c.shopifyId && sid) { c.shopifyId = sid; touched = true; }
      if (!c.email && email) { c.email = email; touched = true; }
      if (!c.phone && phone) { c.phone = phone; touched = true; }
      if (touched) { c.updatedAt = now; updated++; changed = true; }
    }
    c.orders = c.orders || [];
    const i = c.orders.findIndex(x => x.name === entry.name);
    if (i < 0) { c.orders.push(entry); changed = true; }
    else if (JSON.stringify(c.orders[i]) !== JSON.stringify(entry)) { c.orders[i] = entry; changed = true; }
  });
  return { added, updated, appts, changed };
}

function orderEntry_(o) {
  const items = [], entry = { name: o.name, id: String(o.legacyResourceId || ''), date: String(o.createdAt || '').slice(0, 10), total: Number((o.totalPriceSet && o.totalPriceSet.shopMoney.amount) || 0).toFixed(2), items };
  ((o.lineItems && o.lineItems.nodes) || []).forEach(li => {
    items.push((li.quantity || 1) + ' × ' + li.name);
    if (isService_(li.name)) entry.tuning = true;
    const at = {}; (li.customAttributes || []).forEach(a => { at[a.key] = a.value; });
    if (at.Date && !entry.appt) {
      entry.appt = { date: isoDate_(at.Date), label: at.Date, time: at.Time || '', location: at.Location || '', service: li.name.replace(/^Mobile Ski & Snowboard Tuning - /, '') };
      if (o.cancelledAt) entry.appt.cancelled = true;
    }
  });
  if (!entry.tuning) delete entry.tuning;
  if (!entry.id) delete entry.id;
  return entry;
}

// Shop services, not products: wax bars, gift cards and graphics do not make someone a tuning customer.
function isService_(n) {
  return !/beaverwax|gift card|graphic/i.test(n) && /\b(tune|tunes|tuning|tune-?ups?|hot wax|wax service|edge \+ wax|sharpening|grind|season pass|repair|base restoration)\b/i.test(n);
}

function isoDate_(s) {
  const d = new Date(String(s).replace(/^[A-Za-z]{3,},?\s*/, ''));
  if (isNaN(d)) return '';
  return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
}

function formatPhone_(p) {
  const d = String(p).replace(/\D/g, '');
  const n = d.length === 11 && d[0] === '1' ? d.slice(1) : d;
  return n.length === 10 ? '(' + n.slice(0, 3) + ') ' + n.slice(3, 6) + '-' + n.slice(6) : p;
}

/* ---------- Shopify and Drive ---------- */

function getToken_() {
  const props = PropertiesService.getScriptProperties();
  const cached = props.getProperty('TOKEN'), exp = Number(props.getProperty('TOKEN_EXP') || 0);
  if (cached && Date.now() < exp - 300000) return cached;
  const secret = props.getProperty('SHOPIFY_CLIENT_SECRET');
  if (!secret) throw new Error('Add SHOPIFY_CLIENT_SECRET under Project Settings > Script properties, then run install again.');
  const res = UrlFetchApp.fetch('https://' + SHOP + '.myshopify.com/admin/oauth/access_token', {
    method: 'post', payload: { grant_type: 'client_credentials', client_id: CLIENT_ID, client_secret: secret }, muteHttpExceptions: true });
  if (res.getResponseCode() !== 200) throw new Error('Shopify refused the access request (' + res.getResponseCode() + '): ' + res.getContentText().slice(0, 300));
  const j = JSON.parse(res.getContentText());
  props.setProperty('TOKEN', j.access_token);
  props.setProperty('TOKEN_EXP', String(Date.now() + (j.expires_in || 86399) * 1000));
  return j.access_token;
}

const ORDERS_QUERY = 'query($q:String!,$after:String){ orders(first:50, after:$after, query:$q, sortKey:UPDATED_AT){ nodes{ legacyResourceId name createdAt cancelledAt totalPriceSet{shopMoney{amount}} customer{ id displayName firstName lastName defaultEmailAddress{emailAddress} defaultPhoneNumber{phoneNumber} } lineItems(first:20){ nodes{ name quantity customAttributes{key value} } } } pageInfo{hasNextPage endCursor} } }';

function fetchOrders_(since) {
  const out = []; let after = null;
  do {
    const d = gql_(ORDERS_QUERY, { q: 'updated_at:>=' + since, after });
    out.push.apply(out, d.orders.nodes);
    after = d.orders.pageInfo.hasNextPage ? d.orders.pageInfo.endCursor : null;
  } while (after && out.length < 2000);
  return out;
}

function gql_(query, variables) {
  const res = UrlFetchApp.fetch('https://' + SHOP + '.myshopify.com/admin/api/' + API_VERSION + '/graphql.json', {
    method: 'post', contentType: 'application/json', headers: { 'X-Shopify-Access-Token': getToken_() },
    payload: JSON.stringify({ query, variables }), muteHttpExceptions: true });
  if (res.getResponseCode() === 401) { PropertiesService.getScriptProperties().deleteProperty('TOKEN'); throw new Error('Shopify access expired; it will renew on the next run.'); }
  const j = JSON.parse(res.getContentText());
  if (j.errors) throw new Error('Shopify: ' + JSON.stringify(j.errors).slice(0, 300));
  return j.data;
}

function findSyncFile_() {
  let best = null; const it = DriveApp.getFilesByName(SYNC_FILE);
  while (it.hasNext()) { const f = it.next(); if (!f.isTrashed() && (!best || f.getLastUpdated() > best.getLastUpdated())) best = f; }
  return best;
}

function stamp_() { return Utilities.formatDate(new Date(), TZ, 'yyyy-MM-dd HH:mm'); }

/** Prints what the last run did and what is in the sync file (names only, no secrets). */
function status() {
  const p = PropertiesService.getScriptProperties();
  Logger.log('Last result: ' + p.getProperty('LAST_RESULT') + ' | since: ' + p.getProperty('SINCE'));
  const files = []; const it = DriveApp.getFilesByName(SYNC_FILE);
  while (it.hasNext()) { const f = it.next(); files.push(f.getId().slice(0, 6) + ' ' + f.getLastUpdated() + (f.isTrashed() ? ' (trashed)' : '')); }
  Logger.log('Sync files: ' + files.length + ' ' + files.join(' ; '));
  const f = findSyncFile_(); if (!f) return;
  const db = JSON.parse(f.getBlob().getDataAsString() || '{}');
  (db.customers || []).forEach(c => Logger.log(c.name + ' | id ' + c.id + ' | orders ' + (c.orders || []).map(o => o.name + (o.appt ? '*' : '')).join(',')));
}
