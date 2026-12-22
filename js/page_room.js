// Where a new picture goes on a note page (2026-12-22: a picture landed on top of what was written there). Its
// usual place, the middle of what the person sees, as long as that is free; else the free place nearest to it,
// smaller where room is tight. It never lies over writing, typed text, a note, a tape or another picture, and
// nothing on the page moves for it. Numbers only, no page here: tests/page_room.mjs checks it on its own.
const CELL = 6;    // the page is looked at in squares of this many sheet px
const GAP = 12;    // clear paper between a new picture and what is on the page
const EDGE = 8;    // and to the page's edge
const STEP = 0.05; // how much smaller each next size is
const UP = 1.25;   // a place above the usual one counts as this much farther: what is new goes after what is written

// sheet: { w, h }. want: the usual place { x, y, w, h }. solid: [ x0, y0, x1, y1 ] of what fills its whole box.
// ink: strokes as ink.js keeps them ({ px, py, n, W }: their points and width): the paper beside a slanted or a
// curved line is free. around: { t, r, b, l }, the room its buttons take, kept free too where there is enough.
// least: the smallest size, as a share of the usual one. Answers { x, y, w }, or null: the page has no room.
export function freePlace( { sheet, want, solid = [], ink = [], around = null, least = 0.5 } ) {
  const nx = Math.ceil( sheet.w / CELL ), ny = Math.ceil( sheet.h / CELL ), taken = new Uint8Array( nx * ny );
  const cells = ( x0, y0, x1, y1 ) => [ Math.max( 0, Math.floor( x0 / CELL ) ), Math.max( 0, Math.floor( y0 / CELL ) ), Math.min( nx, Math.ceil( x1 / CELL ) ), Math.min( ny, Math.ceil( y1 / CELL ) ) ];
  const take = ( x0, y0, x1, y1 ) => {
    const [ a, b, c, d ] = cells( x0, y0, x1, y1 );
    if ( a < c ) for ( let j = b; j < d; j ++ ) taken.fill( 1, j * nx + a, j * nx + c );
  };
  for ( const r of solid ) take( r[ 0 ] - GAP, r[ 1 ] - GAP, r[ 2 ] + GAP, r[ 3 ] + GAP );
  for ( const s of ink ) {
    const m = GAP + s.W / 2;
    for ( let i = 0; i < s.n; i ++ ) {
      const x0 = s.px[ i && i - 1 ], y0 = s.py[ i && i - 1 ], dx = s.px[ i ] - x0, dy = s.py[ i ] - y0, k = Math.max( 1, Math.ceil( Math.hypot( dx, dy ) / CELL ) );
      for ( let j = 1; j <= k; j ++ ) take( x0 + dx * j / k - m, y0 + dy * j / k - m, x0 + dx * j / k + m, y0 + dy * j / k + m );
    }
  }
  const sums = ( t ) => {
    const n = nx + 1, s = new Int32Array( n * ( ny + 1 ) );
    for ( let y = 0; y < ny; y ++ ) for ( let x = 0; x < nx; x ++ ) s[ ( y + 1 ) * n + x + 1 ] = t[ y * nx + x ] + s[ y * n + x + 1 ] + s[ ( y + 1 ) * n + x ] - s[ y * n + x ];
    return s;
  };
  // is the box free, with this much more around it (over the page's edge there is nothing to cover)?
  const free = ( s, x, y, w, h, m ) => {
    const [ a, b, c, d ] = cells( x - m.l, y - m.t, x + w + m.r, y + h + m.b ), n = nx + 1;
    return s[ d * n + c ] - s[ b * n + c ] - s[ d * n + a ] + s[ b * n + a ] === 0;
  };
  const bare = { t: 0, r: 0, b: 0, l: 0 }, all = sums( taken );
  if ( free( all, want.x, want.y, want.w, want.h, bare ) ) return { x: want.x, y: want.y, w: want.w };
  // the inside of something drawn (a sketch's outline, a table's cell) is used only when nothing else is free
  const inner = closed( taken, nx, ny ), ar = want.h / want.w, cx = want.x + want.w / 2, cy = want.y + want.h / 2;
  for ( const s of [ sums( inner ), all ] )
    for ( let size = 1; size > least - STEP / 2; size -= STEP ) {
      const w = Math.round( want.w * Math.max( size, least ) ), h = w * ar, x0 = Math.round( cx - w / 2 ), y0 = Math.round( ( cy - h / 2 ) * 4 ) / 4;
      for ( const m of around ? [ around, bare ] : [ bare ] ) {
        let best = null, far = Infinity;
        for ( let j = Math.ceil( ( EDGE - y0 ) / CELL ); y0 + j * CELL + h <= sheet.h - EDGE; j ++ )
          for ( let i = Math.ceil( ( EDGE - x0 ) / CELL ); x0 + i * CELL + w <= sheet.w - EDGE; i ++ ) {
            const d = Math.hypot( i, j < 0 ? j * UP : j );
            if ( d < far && free( s, x0 + i * CELL, y0 + j * CELL, w, h, m ) ) { far = d; best = { x: x0 + i * CELL, y: y0 + j * CELL, w }; }
          }
        if ( best ) return best;
      }
    }
  return null;
}
// what is taken, and every free square that nothing free joins to the page's edge
function closed( taken, nx, ny ) {
  const out = new Uint8Array( nx * ny ).fill( 1 ), todo = [];
  const go = ( x, y ) => { const i = y * nx + x; if ( x >= 0 && y >= 0 && x < nx && y < ny && out[ i ] && ! taken[ i ] ) { out[ i ] = 0; todo.push( x, y ); } };
  for ( let x = 0; x < nx; x ++ ) { go( x, 0 ); go( x, ny - 1 ); }
  for ( let y = 0; y < ny; y ++ ) { go( 0, y ); go( nx - 1, y ); }
  while ( todo.length ) { const y = todo.pop(), x = todo.pop(); go( x - 1, y ); go( x + 1, y ); go( x, y - 1 ); go( x, y + 1 ); }
  return out;
}
