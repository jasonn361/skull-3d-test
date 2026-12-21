// The textbook region check (person, 2026-12-19: "follow the textbook"; the trunk muscles had been one set shown
// with the spine, the thorax and the pelvis alike, the neck muscles with the spine). content/textbook_regions.json
// lists, for every layer region (registry "member"), the one existing region the textbooks teach it with and its
// exact parts. Fails when:
//   - a member is shown with no region or with more than one (layer_of), or with another region than the list says
//   - a member's model (manifest) or its parts tree holds a part the list does not, or misses one
//   - one part is in two members of the same region and layer (it would load twice)
//   - a member is missing from the list, or the list names one the registry does not have
//     node tools/regions/check.mjs        exit 0 pass / 1 fail; last line "TEXTBOOK REGIONS: PASS|FAIL"
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve( path.dirname( fileURLToPath( import.meta.url ) ), '..', '..' );
const read = ( p ) => JSON.parse( fs.readFileSync( path.join( ROOT, p ), 'utf8' ) );
const html = fs.readFileSync( path.join( ROOT, 'index.html' ), 'utf8' );
const reg = JSON.parse( html.match( /var REG = (\{.*?\}); \/\/ registry/ )[ 1 ] );
const book = read( 'content/textbook_regions.json' ).members;
const base = ( id ) => ( /_[rl]$/.test( id ) ? id.slice( 0, -2 ) : id );
const problems = [];
const bad = ( s ) => problems.push( s );
const members = reg.regions.filter( ( r ) => r.status === 'member' );
const ready = new Set( reg.regions.filter( ( r ) => r.status === 'ready' && ! r.members ).map( ( r ) => r.id ) );

function treeParts( n, out ) {
  if ( typeof n === 'string' ) { out.add( base( n ) ); return out; }
  if ( Array.isArray( n ) ) { for ( const c of n ) treeParts( c, out ); return out; }
  if ( n && typeof n === 'object' ) {
    if ( typeof n.part === 'string' ) out.add( base( n.part ) );
    for ( const c of n.children || n.nodes || [] ) treeParts( c, out );
  }
  return out;
}
const diff = ( a, b ) => [ ...a ].filter( ( x ) => ! b.has( x ) );

const seen = new Map(); // region|layer|part -> member
for ( const r of members ) {
  const want = book[ r.id ];
  if ( ! want ) { bad( `${ r.id }: not in content/textbook_regions.json (say which region the textbook teaches it with)` ); continue; }
  const lo = r.layer_of || [];
  if ( lo.length !== 1 ) bad( `${ r.id }: shown with ${ lo.length } regions (${ lo.join( ', ' ) }); the textbook puts it with ${ want.region } only` );
  else if ( lo[ 0 ] !== want.region ) bad( `${ r.id }: shown with ${ lo[ 0 ] }; the textbook puts it with ${ want.region }` );
  if ( ! ready.has( want.region ) ) bad( `${ r.id }: ${ want.region } is not an existing region` );
  if ( ( r.layers || [] )[ 0 ] !== want.layer ) bad( `${ r.id }: layer ${ ( r.layers || [] )[ 0 ] }, the list says ${ want.layer }` );
  const listed = new Set( want.parts );
  const man = read( r.manifest );
  const model = new Set( man.parts.map( ( p ) => base( p.id ) ) );
  const tree = treeParts( read( `content/${ r.id }/tree.json` ).nodes, new Set() );
  for ( const [ what, got ] of [ [ 'model', model ], [ 'parts tree', tree ] ] ) {
    const extra = diff( got, listed ), missing = diff( listed, got );
    if ( extra.length ) bad( `${ r.id } ${ what }: not in its textbook list: ${ extra.join( ', ' ) }` );
    if ( missing.length ) bad( `${ r.id } ${ what }: missing from it: ${ missing.join( ', ' ) }` );
  }
  for ( const p of model ) {
    const k = `${ want.region }|${ want.layer }|${ p }`;
    if ( seen.has( k ) ) bad( `${ p }: in ${ seen.get( k ) } and ${ r.id }, both ${ want.layer } of ${ want.region }` );
    else seen.set( k, r.id );
  }
}
for ( const id of Object.keys( book ) ) if ( ! members.some( ( r ) => r.id === id ) ) bad( `content/textbook_regions.json names ${ id }, which the registry does not have` );

for ( const p of problems ) console.log( '  FAIL ' + p );
console.log( `${ members.length } layer regions checked against content/textbook_regions.json` );
console.log( 'TEXTBOOK REGIONS: ' + ( problems.length ? 'FAIL' : 'PASS' ) );
process.exit( problems.length ? 1 : 0 );
