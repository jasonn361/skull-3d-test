// Memory tips (content/skull_tips.json): one per bone (left and right share it), one per
// tooth position and jaw, one per class. Loaded after the first frame is under way; if the
// file cannot be loaded the page works without tips.

let data = null;

export function loadTips( url = 'content/skull_tips.json' ) {
  return fetch( url, { cache: 'no-cache' } )
    .then( ( r ) => { if ( ! r.ok ) throw new Error( 'HTTP ' + r.status ); return r.json(); } )
    .then( ( d ) => {
      if ( ! d || ! d.label || ! d.more_label || ! d.less_label || ! d.bones || ! d.teeth || ! d.classes ) throw new Error( 'unexpected content' );
      data = d;
      return d;
    } )
    .catch( ( e ) => { console.warn( 'memory tips not loaded:', e && e.message ); data = null; return null; } );
}

export const tipsData = () => data;

// Where a manifest part's tip lives. Paired bones carry their side (manifest "side": L or R)
// as an id suffix _l / _r; teeth carry their FDI number (first digit 1 or 2 upper jaw,
// 3 or 4 lower jaw; second digit the position 1 to 7 in the quadrant).
export function tipKey( part ) {
  if ( part.fdi ) {
    const q = Math.floor( part.fdi / 10 ), n = part.fdi % 10;
    const jaw = q === 1 || q === 2 ? 'upper' : q === 3 || q === 4 ? 'lower' : null;
    return { kind: 'tooth', pos: String( n ), jaw };
  }
  const suffix = part.side === 'L' ? '_l' : part.side === 'R' ? '_r' : '';
  const base = suffix && part.id.endsWith( suffix ) ? part.id.slice( 0, - suffix.length ) : part.id;
  return { kind: 'bone', base };
}

// { hook: {vi, en}, more: {vi, en} } or null
export function tipFor( part ) {
  if ( ! data || ! part ) return null;
  const k = tipKey( part );
  const tip = k.kind === 'tooth' ? data.teeth[ k.pos ]?.[ k.jaw ] : data.bones[ k.base ];
  return tip && tip.hook && tip.more ? tip : null;
}

// Class tip: both tooth classes share the "teeth" tip.
export function classTipKey( cls ) { return /^teeth/.test( cls ) ? 'teeth' : cls; }
export function classTipFor( cls ) {
  if ( ! data ) return null;
  const tip = data.classes[ classTipKey( cls ) ];
  return tip && tip.hook && tip.more ? tip : null;
}
