// The Study page ("Học", the 2026-12 redesign): today's review, the part last studied, the numbers, and the
// regions and layers to open. It lies over the stage, beside the rail (html[data-page="home"]); main.js opens
// and closes it. The model stays as it was behind it (a playing animation is paused: main.js setPage).
// - The review's numbers come from feat_review.js (homeData): the plan of today, the overview, and how far
//   each region in view has got.
// - The regions and layers are the region picker's own choice (region_picker.js), drawn as cards.
// - Kept between visits: one small record (skull.home: the part last studied, and how far each region had got
//   when it was last in view, since a region's questions are only read while it is open) and the small
//   picture of that part (skull.home.pic). Neither holds anything of the notes or the answers.
import { t, fill, nameOf, capFirst, getLang } from './i18n.js';
import { RegionPicker } from './region_picker.js';
import { takeStill, canTakeStill } from './still.js';

const KEY = 'skull.home', PIC_KEY = 'skull.home.pic';
const THUMB = 96; // the picture of the part last studied: CSS px a side, drawn at twice that
const MIX = () => ( typeof window !== 'undefined' && window.SkullMix ) || null;

const el = ( tag, cls, text ) => {
  const e = document.createElement( tag );
  if ( cls ) e.className = cls;
  if ( text != null ) e.textContent = text;
  return e;
};
const pct = ( x ) => ( x == null ? '–' : Math.round( x * 100 ) + '%' );
const both = ( x ) => x && typeof x === 'object' && ( typeof x.vi === 'string' || typeof x.en === 'string' );

// ---- what is kept ----
function validLast( l ) {
  return !! l && typeof l === 'object' && typeof l.section === 'string' && typeof l.part === 'string' && both( l.name );
}
function read() {
  let d = null;
  try { d = JSON.parse( localStorage.getItem( KEY ) || 'null' ); } catch ( e ) { d = null; }
  const ok = d && typeof d === 'object';
  return { v: 1, last: ok && validLast( d.last ) ? d.last : null, regions: ok && d.regions && typeof d.regions === 'object' ? d.regions : {} };
}
function write( d ) {
  try { localStorage.setItem( KEY, JSON.stringify( d ) ); return true; } catch ( e ) { return false; } // full or private: for this visit only
}
function readPic() {
  try {
    const d = JSON.parse( localStorage.getItem( PIC_KEY ) || 'null' );
    return d && typeof d.url === 'string' && /^data:image\/(webp|png);base64,/.test( d.url ) ? d : null;
  } catch ( e ) { return null; }
}

// The small picture of a part as the 3D view shows it now: a square around the part, on no background
// (the tile behind it follows the look). Null when the view cannot draw or the part has no place.
export function partPicture( app, id ) {
  const v = app && app.viewer;
  if ( ! v || ! id || app.viewLease || ! canTakeStill( app ) ) return null;
  let fit = null;
  try { fit = v.fitSphere( id ); } catch ( e ) { fit = null; }
  if ( ! fit || ! fit.target ) return null;
  const cam = v.camera;
  cam.updateMatrixWorld();
  // the part's middle in the camera's own space (the still is drawn with the target in the middle of the view)
  const m = cam.matrixWorldInverse.elements, c = fit.target;
  const x = m[ 0 ] * c.x + m[ 4 ] * c.y + m[ 8 ] * c.z + m[ 12 ];
  const y = m[ 1 ] * c.x + m[ 5 ] * c.y + m[ 9 ] * c.z + m[ 13 ];
  const z = m[ 2 ] * c.x + m[ 6 ] * c.y + m[ 10 ] * c.z + m[ 14 ];
  if ( ! ( z < - 1e-6 ) ) return null;
  const w = v.width, h = v.height, tanV = Math.tan( cam.fov * Math.PI / 360 );
  if ( ! ( w > 0 && h > 0 && tanV > 0 ) ) return null;
  const rh = Math.max( fit.r || 0, 0.01 ) * 1.3 / ( - z * tanV ) / 2, rw = rh * h / w; // half the square, as shares of the view
  const u = ( x / ( - z * tanV * w / h ) + 1 ) / 2, vv = ( 1 - y / ( - z * tanV ) ) / 2;
  try {
    return takeStill( app, null, ( canvas ) => {
      const out = document.createElement( 'canvas' );
      out.width = out.height = THUMB * 2;
      out.getContext( '2d' ).drawImage( canvas, 0, 0, out.width, out.height );
      let url = out.toDataURL( 'image/webp', 0.82 );
      if ( url.indexOf( 'data:image/webp' ) !== 0 ) url = out.toDataURL( 'image/png' ); // (Safari writes no WebP)
      out.width = out.height = 1;
      return url;
    }, { crop: [ u - rw, vv - rh, u + rw, vv + rh ], w: THUMB, h: THUMB, ratio: 2 } ) || null;
  } catch ( e ) { return null; }
}

// ---- the regions and layers, as cards ----
// The picker's own ticks, rules and choice (RegionPicker); only what is drawn differs. extra: { sum, go (the
// page's foot), colour( layer ), progress( region ) -> { known, learning, items } | null }.
class HomePicker extends RegionPicker {
  get rowClass() { return 'home-region'; }
  hintText() { return t( 'home_pick_hint' ); }

  build() {
    const p = this.panel, x = this.extra;
    p.textContent = '';
    const head = el( 'div', 'home-pick-head' );
    const title = el( 'h2', 'home-h', t( 'picker_title' ) );
    title.id = 'home-pick-title';
    this.hint = el( 'p', 'home-pick-hint', this.hintText() );
    this.hint.setAttribute( 'aria-live', 'polite' );
    head.append( title, this.hint );
    p.append( head );
    for ( const g of this.groups() ) {
      if ( g.id ) p.append( el( 'h3', 'home-group', t( 'picker_group_' + g.id ) ) );
      const cards = el( 'div', 'home-regions' );
      for ( const r of g.regions ) cards.append( this.row( r ) );
      p.append( cards );
    }
    p.append( el( 'h3', 'home-group', t( 'picker_layers' ) ) );
    this.layerBox = el( 'div', 'home-layers' );
    this.layerBox.setAttribute( 'role', 'group' );
    this.layerBox.setAttribute( 'aria-label', t( 'picker_layers' ) );
    this.layerNote = el( 'p', 'home-layer-note' );
    p.append( this.layerBox, this.layerNote );
    this.sum = x.sum;
    this.go = x.go;
    p.setAttribute( 'aria-labelledby', 'home-pick-title' );
    this.sync();
  }

  // a region's card: its picture with the tick, its name, its layers, and how far the review has got in it
  row( r ) {
    const ready = this.ready( r ), x = this.extra;
    const b = el( 'button', 'home-region' + ( ready ? '' : ' soon' ) );
    b.type = 'button';
    b.dataset.region = r.id;
    if ( ready ) b.setAttribute( 'role', 'checkbox' ); else b.setAttribute( 'aria-disabled', 'true' );
    const pic = el( 'span', 'home-region-pic' );
    const img = new Image();
    img.alt = '';
    img.decoding = 'async';
    img.addEventListener( 'error', () => img.remove() ); // no picture of this region yet: the plain tile
    img.src = 'img/home/' + r.id + '.webp';
    const tick = el( 'span', 'home-tick' );
    tick.setAttribute( 'aria-hidden', 'true' );
    pic.append( img, tick );
    const words = el( 'span', 'home-region-words' );
    words.append( el( 'span', 'home-region-name', nameOf( r.label ) ) );
    const lay = el( 'span', 'home-region-layers' );
    if ( ready ) {
      const ids = ( MIX()?.layersOf( this.registry, r.id ) || r.layers || [ 'bone' ] ).filter( ( id ) => id === 'bone' || this.layerName( id ) );
      const dots = el( 'span', 'home-dots' );
      dots.setAttribute( 'aria-hidden', 'true' );
      for ( const id of ids ) { const d = el( 'span', 'home-dot' ); d.style.setProperty( '--layer-c', x.colour?.( id ) || 'currentColor' ); dots.append( d ); }
      lay.append( dots, el( 'span', null, fill( t( ids.length === 1 ? 'home_layers_1' : 'home_layers_n' ), { n: ids.length } ) ) );
      lay.title = ids.map( ( id ) => this.layerName( id ) ).filter( Boolean ).join( ', ' );
    } else lay.append( el( 'span', null, t( 'picker_soon' ) ) );
    const prog = ready ? x.progress?.( r.id ) : null;
    const started = !! prog && prog.items > 0 && prog.known + prog.learning > 0;
    const bar = el( 'span', 'home-bar' );
    bar.setAttribute( 'aria-hidden', 'true' );
    const known = el( 'span', 'home-bar-known' ), learning = el( 'span', 'home-bar-learning' );
    if ( started ) { known.style.width = ( 100 * prog.known / prog.items ) + '%'; learning.style.width = ( 100 * prog.learning / prog.items ) + '%'; }
    bar.append( known, learning );
    words.append( lay );
    if ( ready ) words.append( bar, el( 'span', 'home-region-prog', started ? fill( t( 'home_known' ), { k: prog.known, n: prog.items } ) : t( 'home_not_started' ) ) );
    b.append( pic, words );
    b.addEventListener( 'click', () => this.choose( r ) );
    return b;
  }

}

// ---- the page ----
// o: { box, registry, current (the section's id), hasReview, sectionName(), layerName( id ), layerColour( id ),
//      layersOff(), onPick( id, layers ), onReview(), onPart( last ) }
export class Home {
  constructor( o ) {
    this.o = o;
    this.box = o.box;
    const $ = ( id ) => document.getElementById( id );
    this.el = {
      scroll: $( 'home-scroll' ), streak: $( 'home-streak' ), today: $( 'home-today' ), where: $( 'home-where' ), line: $( 'home-today-line' ),
      note: $( 'home-today-note' ), start: $( 'home-start' ), last: $( 'home-last' ), lastImg: $( 'home-last-img' ), lastName: $( 'home-last-name' ),
      lastWay: $( 'home-last-way' ), lastStep: $( 'home-last-step' ), lastBar: $( 'home-last-bar' ), lastPos: $( 'home-last-pos' ),
      stats: $( 'home-stats' ), sum: $( 'home-sum' ), go: $( 'home-go' ),
    };
    this.kept = read();
    this.data = null; // feat_review.js homeData()
    this.review = o.hasReview ? 'wait' : 'none'; // 'wait' (the answers are being read), 'ready', 'none' (no questions here)
    this.shown = false;
    this.picker = new HomePicker( { panel: document.getElementById( 'home-pick' ), registry: o.registry, current: o.current, layerName: o.layerName,
      layersOff: o.layersOff, onPick: o.onPick,
      extra: { sum: this.el.sum, go: this.el.go, colour: o.layerColour, progress: ( id ) => this.progressOf( id ) } } );
    this.el.go.addEventListener( 'click', () => this.picker.show() );
    this.el.start.addEventListener( 'click', () => o.onReview?.() );
    this.el.last.addEventListener( 'click', () => { if ( this.kept.last ) o.onPart?.( this.kept.last ); } );
    this.el.lastImg.addEventListener( 'error', () => { this.el.lastImg.hidden = true; } );
    this.render();
  }

  // how far a region has got: as the review counts it now (the region is in view), else as it was last seen
  progressOf( id ) {
    const live = this.data?.regions?.[ id ];
    if ( live && live.items ) return { known: live.known, learning: live.learning, items: live.items };
    const k = this.kept.regions[ id ];
    return k && k.n > 0 ? { known: k.k || 0, learning: k.l || 0, items: k.n } : null;
  }

  // the review's numbers (null: none yet); done: the review has started or will not come
  setData( data, done = false ) {
    this.data = data || null;
    if ( data ) this.review = 'ready'; else if ( done && this.review === 'wait' ) this.review = 'none';
    let changed = false;
    for ( const [ id, p ] of Object.entries( data?.regions || {} ) ) {
      if ( ! p || ! ( p.items > 0 ) ) continue;
      const was = this.kept.regions[ id ];
      if ( was && was.k === p.known && was.l === p.learning && was.n === p.items ) continue;
      this.kept.regions[ id ] = { k: p.known, l: p.learning, n: p.items };
      changed = true;
    }
    if ( changed ) write( this.kept );
    if ( this.shown ) { this.render(); if ( changed ) this.picker.refresh(); }
  }

  // the part in view: its record (section, part, region, name and way in both languages, i of n) and, when
  // the view could be drawn, its small picture
  remember( rec, pic = null ) {
    if ( ! validLast( rec ) ) return;
    this.kept = { ...read(), regions: this.kept.regions };
    this.kept.last = { ...rec, at: Date.now() };
    write( this.kept );
    if ( pic ) { try { localStorage.setItem( PIC_KEY, JSON.stringify( { section: rec.section, part: rec.part, url: pic } ) ); } catch ( e ) { /* no room: the region's picture stands in */ } }
    if ( this.shown ) this.renderLast();
  }
  get last() { return this.kept.last; }

  // the page comes (the ticks as the section in view, the numbers as they are now) or goes
  show( on ) {
    this.shown = !! on;
    if ( ! on ) { this.picker.unsay(); return; }
    const kept = read();
    this.kept = { ...kept, regions: { ...kept.regions, ...this.kept.regions } };
    this.picker.reset();
    this.picker.refresh();
    this.render();
    this.el.scroll.scrollTop = 0;
  }

  // the words again (the language changed, the layer names arrived)
  refresh() {
    this.picker.refresh();
    this.render();
  }

  render() {
    this.renderToday();
    this.renderLast();
    this.renderStats();
  }

  renderToday() {
    const e = this.el, d = this.data;
    e.today.hidden = this.review === 'none';
    if ( e.today.hidden ) return;
    const where = this.o.sectionName?.() || '';
    e.where.textContent = where ? ' · ' + where : '';
    e.start.toggleAttribute( 'data-wait', ! d );
    if ( ! d ) {
      e.line.textContent = t( 'home_wait' );
      e.note.hidden = true;
      // (the button comes with the answers, a moment after the page: unseen, it keeps its place until then, as the
      // numbers do, so that nothing below them moves)
      e.start.textContent = '\u00a0';
      e.start.hidden = false;
      return;
    }
    const plan = d.plan, total = plan ? plan.total : 0;
    // what today holds in plain words; once it is done, that it is done and when the next review comes
    // (the button below then offers more practice)
    e.line.textContent = total ? fill( t( plan.due && plan.fresh ? 'dash_daily_both' : plan.due ? 'dash_daily_due' : 'dash_daily_new' ), { due: plan.due, new: plan.fresh } )
      : ( plan && plan.done ) || t( 'dash_daily_none' );
    const note = plan && plan.paused ? t( 'review_only_today' ) : '';
    e.note.textContent = note;
    e.note.hidden = ! note;
    e.start.textContent = total ? fill( t( 'dash_start_n' ), { n: total } ) : fill( t( 'dash_start_more' ), { n: d.quick } );
    e.start.hidden = false;
    e.start.disabled = ! plan || ( ! total && ! d.canAsk );
  }

  renderLast() {
    const e = this.el, last = this.kept.last;
    e.last.hidden = ! last;
    if ( ! last ) return;
    const l = getLang(), pick = ( x ) => ( x && ( x[ l ] || x.en ) ) || '';
    const name = capFirst( pick( last.name ) );
    e.lastName.textContent = name;
    // where it is, in two steps: its region, then the outermost group above it in the parts list (a group named
    // as the region is said once; the groups further in are on its card)
    const region = ( this.o.registry.regions || [] ).find( ( r ) => r.id === last.region );
    const way = [];
    for ( const w of [ region && region.label, ...( Array.isArray( last.way ) ? last.way : [] ) ] ) {
      const s = capFirst( pick( w ) );
      if ( s && way.length < 2 && ! way.some( ( x ) => x.toLocaleLowerCase( l ) === s.toLocaleLowerCase( l ) ) ) way.push( s );
    }
    e.lastWay.textContent = '';
    way.forEach( ( s, i ) => {
      if ( i ) { const sep = el( 'span', 'sep', '›' ); sep.setAttribute( 'aria-hidden', 'true' ); e.lastWay.append( sep ); }
      e.lastWay.append( s );
    } );
    e.lastWay.hidden = ! way.length;
    const stepped = last.n > 1 && last.i >= 1 && last.i <= last.n;
    e.lastStep.hidden = ! stepped;
    if ( stepped ) {
      e.lastPos.textContent = fill( t( 'step_pos' ), { i: last.i, n: last.n } );
      e.lastBar.style.width = ( 100 * last.i / last.n ) + '%';
    }
    // the student's own view of the part when it was kept; else the region's picture
    const pic = readPic();
    const src = pic && pic.section === last.section && pic.part === last.part ? pic.url : last.region ? 'img/home/' + last.region + '.webp' : '';
    e.lastImg.hidden = ! src;
    if ( src && e.lastImg.getAttribute( 'src' ) !== src ) e.lastImg.src = src;
    e.last.setAttribute( 'aria-label', fill( t( 'home_continue_say' ), { name } ) + ( way.length ? ' (' + way.join( ', ' ) + ')' : '' ) );
  }

  renderStats() {
    const e = this.el, ov = this.data?.ov || null;
    e.stats.hidden = ! ov && this.review !== 'wait';
    e.streak.hidden = ! ( ov && ov.streak > 0 );
    if ( e.stats.hidden ) return;
    if ( ov?.streak > 0 ) {
      e.streak.lastElementChild.textContent = fill( t( ov.streak === 1 ? 'home_streak_1' : 'home_streak_n' ), { n: ov.streak } );
      e.streak.title = ov.streak + ' ' + t( ov.streak === 1 ? 'dash_streak_1' : 'dash_streak' );
    }
    e.stats.textContent = '';
    const tile = ( big, small ) => {
      const d = el( 'div', 'home-stat' );
      d.append( el( 'p', 'home-stat-n', big ), el( 'p', 'home-stat-w', capFirst( small ) ) );
      e.stats.append( d );
    };
    // (the short labels: the review's own page says the rest, today's right share and the week's count; a dash while the
    // answers are being read)
    const n = ( say ) => ( ov ? String( say( ov ) ) : pct( null ) );
    tile( n( ( o ) => o.streak ), t( ov?.streak === 1 ? 'dash_streak_1' : 'dash_streak' ) );
    tile( n( ( o ) => o.today ), t( 'dash_today_none' ) );
    tile( n( ( o ) => pct( o.weekAcc ) ), t( 'dash_week_none' ) );
    tile( n( ( o ) => o.known + '/' + o.items ), t( 'dash_known' ) );
  }
}
