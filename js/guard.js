// The crash guard: a level that ended the page is left alone on the next visits.
// On a device where a level kills the page (the browser runs out of memory while parsing it or
// drawing it for the first time), the next visit would try the same level again and die again.
// The guard makes such a death happen once: while a level that has not yet proved itself on this
// device is being parsed or is on screen, its name is kept in the tab's sessionStorage (the
// marker); a tab that the browser loads again after its page died still has it, and the next
// visit notes that level as bad for a while. A level that stayed on screen long enough is
// proved and never marked again. A death also holds back everything richer that has not proved
// itself: a level that ran out of memory says the richer ones would too.
// No DOM, no clock and no timers of its own: storage, the clock and the timer functions are
// passed in, so the rules can be run with hand-made storage and time (the self-test does).
// The inline script in index.html holds a short copy of rules 2 and 3 (it runs before any
// module can, and has nothing but storage to go by): keep the two the same.

export const GUARD_KEY = 'skull.guard'; // localStorage: { v: 1, ok: [ names ], bad: { name: { n, until } } }
export const RISK_KEY = 'skull.risk'; // sessionStorage: the name of the level at risk
export const NAMES = [ 'low', 'medium', 'full' ];
const DAY = 24 * 60 * 60 * 1000;
// a first death bans the level for 3 days, a second for 30, every further one for 180
const BAN_DAYS = [ 3, 30, 180 ];
const PROVE_MS = 5000; // on screen this long in a row (visible, most of the model shown): proved
const LINGER_MS = 2000; // a parsed level not put on screen stays at risk this long
// Proved only with most of the model shown: a level shown for a few parts has not put most of
// its data into the graphics memory yet.
const PROVE_SHARE = 0.9;

const isPlain = ( v ) => !! v && typeof v === 'object' && ! Array.isArray( v );
const isNumber = ( v ) => typeof v === 'number' && Number.isFinite( v );

// The lasting state from its stored text. Malformed pieces are ignored one by one; unknown level
// names are dropped; a ban that ends further ahead than its own length (3, 30 or 180 days by its
// count) is cut to that length from now (a clock that was wrong at the death, or a broken value,
// must never make a ban longer than it was meant to be).
export function readGuard( text, now ) {
  const g = { ok: [], bad: {} };
  let d = null;
  try { d = JSON.parse( text || 'null' ); } catch ( e ) { return g; }
  if ( ! isPlain( d ) || d.v !== 1 ) return g;
  if ( Array.isArray( d.ok ) ) for ( const n of d.ok ) if ( NAMES.includes( n ) && ! g.ok.includes( n ) ) g.ok.push( n );
  if ( isPlain( d.bad ) ) {
    for ( const n of NAMES ) {
      const b = d.bad[ n ];
      if ( isPlain( b ) && Number.isInteger( b.n ) && b.n >= 1 && isNumber( b.until ) ) g.bad[ n ] = { n: b.n, until: Math.min( b.until, now + banDays( b.n ) * DAY ) };
    }
  }
  return g;
}
const banDays = ( n ) => BAN_DAYS[ Math.min( n, 3 ) - 1 ];
// The stored text. The bans always in the order low, medium, full (the order readGuard gives), so
// that the same state always gives the same text: the start of a visit writes the text back only
// when it differs, and the inline script writes the same text for the same state.
export function writeGuard( g ) {
  const bad = {};
  for ( const n of NAMES ) if ( g.bad[ n ] ) bad[ n ] = { n: g.bad[ n ].n, until: g.bad[ n ].until };
  return JSON.stringify( { v: 1, ok: g.ok, bad } );
}

// Rule 2: the page died while that level was at risk. Its ban grows with every death; it is no
// longer proved. A new object; g is not changed.
export function afterDeath( g, level, now ) {
  const n = ( g.bad[ level ]?.n || 0 ) + 1;
  return {
    ok: g.ok.filter( ( x ) => x !== level ),
    bad: { ...g.bad, [ level ]: { n, until: now + banDays( n ) * DAY } },
  };
}

// Rule 3: the levels left alone in a visit that starts at now (a ban that has ended is tried again
// like any level not proved; its entry stays, so that the next death lasts longer).
export function bannedAt( g, now ) { return NAMES.filter( ( n ) => g.bad[ n ] && g.bad[ n ].until > now ); }

// Rule 3 (a death holds back everything richer): a level is allowed in a visit that starts at now
// when it is not banned AND it is proved on this device or no poorer level is banned. A level
// that is not allowed is never downloaded, parsed or shown in that visit. Does not depend on the
// usual choice.
export function allowedAt( g, now ) {
  const banned = bannedAt( g, now );
  return NAMES.filter( ( n, i ) => ! banned.includes( n ) && ( g.ok.includes( n ) || ! NAMES.slice( 0, i ).some( ( p ) => banned.includes( p ) ) ) );
}
export function offAt( g, now ) { const a = allowedAt( g, now ); return NAMES.filter( ( n ) => ! a.includes( n ) ); }

// Rule 3: the first model, from the usual choice (base: what the page would choose with no ban)
// and the levels that are not allowed (off): the richest allowed level not richer than base, else
// the poorest allowed level above it; null when no level is allowed (the guard's card).
export function firstLevel( base, off ) {
  const i = NAMES.indexOf( base );
  const order = [ i ];
  for ( let x = i - 1; x >= 0; x -- ) order.push( x );
  for ( let x = i + 1; x < NAMES.length; x ++ ) order.push( x );
  for ( const x of order ) if ( ! off.includes( NAMES[ x ] ) ) return NAMES[ x ];
  return null;
}

// Rule 1 (the marker and the proving) and rule 2 (at the start of a visit), on the storage given.
// { local, session }: objects with getItem, setItem, removeItem (they may throw: every call is
// wrapped, and a storage that fails only costs the guard its memory); now(): epoch ms;
// setTimer( fn, ms ) / clearTimer( id ): one-shot timers; warn( text ): one console line.
// on false: the guard does nothing at all (level= in the address, the self-test).
export class Guard {

  constructor( { on = true, local, session, now, setTimer, clearTimer, warn } = {} ) {
    this.on = !! on;
    this._local = local;
    this._session = session;
    this._now = now || ( () => Date.now() );
    this._set = setTimer || ( ( fn, ms ) => setTimeout( fn, ms ) );
    this._clear = clearTimer || ( ( id ) => clearTimeout( id ) );
    this._warn = warn || ( () => {} );
    this.proveMs = PROVE_MS; // a test hook may shorten these
    this.lingerMs = LINGER_MS;
    this.g = { ok: [], bad: {} };
    this.banned = []; // decided at the start of the visit and kept for the whole visit
    this.off = []; // not allowed in this visit (banned, or held back by a ban of a poorer level)
    this.died = null; // the level that ended the page last time (rule 2), for read-outs
    this.risk = null; // the marker as last written
    this._parsing = []; // levels being parsed, oldest first
    this._linger = null; // { name, timer }: a parsed level not on screen, at risk a little longer
    this._screen = { level: null, share: 0, visible: true };
    this._prove = null; // { level, timer }
  }

  // ---- storage, every call wrapped
  _get( store, key ) { try { return store ? store.getItem( key ) : null; } catch ( e ) { return null; } }
  _put( store, key, text ) { try { if ( store ) store.setItem( key, text ); } catch ( e ) { /* full, private mode or switched off */ } }
  _drop( store, key ) { try { if ( store ) store.removeItem( key ); } catch ( e ) { /* as above */ } }
  _read() { return readGuard( this._get( this._local, GUARD_KEY ), this._now() ); }

  // Start of a visit: rule 2 (the inline script has usually done it already; then the marker is
  // gone and nothing happens here), then the bans of this visit and the levels not allowed in it
  // (this.off; fixed for the visit). Returns the banned levels.
  // The stored text is written back when it is not what the guard would write for what it read
  // (a ban end that was cut, pieces that were dropped): a cut that is never stored is worked out
  // again from the clock of every visit, and such a ban would never end. One write at most, with
  // rule 2's own; nothing when nothing is stored.
  start() {
    if ( ! this.on ) return [];
    const now = this._now();
    const text = this._get( this._local, GUARD_KEY );
    this.g = readGuard( text, now );
    let died = false;
    const was = this._get( this._session, RISK_KEY );
    if ( was !== null ) {
      this._drop( this._session, RISK_KEY );
      if ( NAMES.includes( was ) ) {
        this.g = afterDeath( this.g, was, now );
        died = true;
        this.died = was;
        this._warn( 'guard: the page ended while ' + was + ' was at risk: ' + was + ' is left alone for ' + Math.round( ( this.g.bad[ was ].until - now ) / DAY ) + ' days' );
      }
    }
    const out = writeGuard( this.g );
    if ( out !== text && ( died || text !== null ) ) this._put( this._local, GUARD_KEY, out );
    this.banned = bannedAt( this.g, now );
    this.off = offAt( this.g, now );
    return this.banned.slice();
  }
  // not allowed in this visit: never downloaded, parsed or shown
  isOff( name ) { return this.on && this.off.includes( name ); }
  proved( name ) { return this.g.ok.includes( name ); }

  // A level is about to be parsed, or its parse ended (also when it failed).
  parsing( name ) {
    if ( ! this.on ) return;
    this._parsing.push( name );
    this._sync();
  }
  parsed( name ) {
    if ( ! this.on ) return;
    const i = this._parsing.lastIndexOf( name );
    if ( i >= 0 ) this._parsing.splice( i, 1 );
    if ( name !== this._screen.level && ! this.proved( name ) ) {
      if ( this._linger ) this._clear( this._linger.timer );
      const linger = { name, timer: 0 };
      linger.timer = this._set( () => { if ( this._linger === linger ) { this._linger = null; this._sync(); } }, this.lingerMs );
      this._linger = linger;
    }
    this._sync();
  }

  // What is on screen: the level (or null), the share of the whole model's triangles shown at that
  // level (0 .. 1), whether the page is visible (false after pagehide too).
  screen( level, share, visible ) {
    if ( ! this.on ) return;
    this._screen = { level: level || null, share: isNumber( share ) ? share : 0, visible: !! visible };
    this._sync();
  }

  // The marker and the proving timer follow the state; nothing polls.
  _sync() {
    if ( ! this.on ) return;
    const sc = this._screen;
    let risk = null;
    if ( sc.visible ) {
      // a parse names its level while it runs; then a level parsed a moment ago and not shown
      // (its 2 s: a death right after a parse is the parse's, even when the level on screen is
      // not proved yet either); then the level on screen
      for ( let i = this._parsing.length - 1; i >= 0 && ! risk; i -- ) if ( ! this.proved( this._parsing[ i ] ) ) risk = this._parsing[ i ];
      if ( ! risk && this._linger && ! this.proved( this._linger.name ) ) risk = this._linger.name;
      if ( ! risk && sc.level && ! this.proved( sc.level ) ) risk = sc.level;
    }
    if ( risk !== this.risk ) {
      this.risk = risk;
      if ( risk ) this._put( this._session, RISK_KEY, risk ); else this._drop( this._session, RISK_KEY );
    }
    const want = sc.visible && sc.level && ! this.proved( sc.level ) && sc.share >= PROVE_SHARE ? sc.level : null;
    if ( this._prove && this._prove.level !== want ) { this._clear( this._prove.timer ); this._prove = null; }
    if ( want && ! this._prove ) {
      const p = { level: want, timer: 0 };
      p.timer = this._set( () => { if ( this._prove === p ) { this._prove = null; this._proveNow( p.level ); } }, this.proveMs );
      this._prove = p;
    }
  }

  // The level stayed on screen long enough: proved on this device, for good.
  _proveNow( level ) {
    if ( ! this.on ) return;
    // read again first: another tab may have noted something since
    const g = this._read();
    if ( ! g.ok.includes( level ) ) g.ok.push( level );
    this.g = g;
    this._put( this._local, GUARD_KEY, writeGuard( g ) );
    this._sync();
  }

  // Switches the guard on or off (the self-test's wired cases). Off: timers stop, the marker is
  // left as it is (the caller puts storage back). On: the lasting state is read again.
  setOn( on ) {
    this.on = !! on;
    if ( this._prove ) { this._clear( this._prove.timer ); this._prove = null; }
    if ( this._linger ) { this._clear( this._linger.timer ); this._linger = null; }
    this._parsing = [];
    this.risk = null;
    if ( this.on ) { this.g = this._read(); this.risk = this._get( this._session, RISK_KEY ); this._sync(); }
  }

  // For read-outs and tests: { ok, bad, risk, banned, off, died, proving }.
  state() {
    return { on: this.on, ok: this.g.ok.slice(), bad: JSON.parse( JSON.stringify( this.g.bad ) ), risk: this.on ? this.risk : null,
      banned: this.banned.slice(), off: this.off.slice(), died: this.died, proving: this._prove ? this._prove.level : null };
  }
}
