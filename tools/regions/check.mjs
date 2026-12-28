// The textbook region check (person, 2026-12-19: "follow the textbook"; the trunk muscles had been one set shown
// with the spine, the thorax and the pelvis alike, the neck muscles with the spine). content/textbook_regions.json
// lists, for every layer region (registry "member"), the one existing region the textbooks teach it with and its
// exact parts. Fails when:
//   - a member is shown with no region or with more than one (layer_of), or with another region than the list says
//   - a member's model (manifest) or its parts tree holds a part the list does not, or misses one
//   - one part is in two members of the same region and layer (it would load twice)
//   - a member is missing from the list, or the list names one the registry does not have
//   - a ready view made of other regions does not have the short name js/mix.js gives such a choice
//     node tools/regions/check.mjs        exit 0 pass / 1 fail; last line "TEXTBOOK REGIONS: PASS|FAIL"
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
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

// (2026-12-21) A part's group ("Nhóm" on its card) is its class's name in the manifest. A joined view (any mix of
// regions and layers) joins the members' class lists key by key and keeps the FIRST member's name, so two regions
// that can load together must name the same class the same way: the larynx cartilages' class "bone" named "Sụn"
// once made every bone of the whole-body view "Nhóm: Sụn". Checked for every region that can be joined (not the
// ones shown only alone), which covers every mix view.
const classNames = new Map(); // class -> { names, from }
for ( const r of reg.regions ) {
  if ( r.members || r.mix || r.group === 'tissue' || r.cut_of ) continue;
  const f = r.manifest || ( r.id === 'skull' ? 'models/manifest.json' : `models/${ r.id }/manifest.json` );
  if ( ! fs.existsSync( path.join( ROOT, f ) ) ) continue;
  const man = read( f );
  for ( const p of man.parts ) if ( ! ( man.classes || {} )[ p.class ] ) bad( `${ r.id }: ${ p.id } has class ${ p.class }, which its manifest does not name` );
  for ( const [ k, v ] of Object.entries( man.classes || {} ) ) {
    const was = classNames.get( k );
    if ( ! was ) classNames.set( k, { names: v, from: r.id } );
    else if ( was.names.vi !== v.vi || was.names.en !== v.en ) bad( `class "${ k }": ${ was.from } names it ${ was.names.vi } / ${ was.names.en }, ${ r.id } names it ${ v.vi } / ${ v.en } (a view with both shows one name for all of them)` );
  }
}

// (person, 2026-12-28) A view of several regions or layers is never named by all of them joined with "+": the ready views
// made of other regions carry the name js/mix.js gives such a choice (nameOf), here and in js/i18n.js (which the page's
// own check compares with the registry's); every other choice gets it there when it is made.
{
  const box = {};
  vm.runInNewContext( fs.readFileSync( path.join( ROOT, 'js', 'mix.js' ), 'utf8' ), box );
  const M = box.SkullMix, words = fs.readFileSync( path.join( ROOT, 'js', 'i18n.js' ), 'utf8' );
  const same = ( a, b ) => !! a && a.vi === b.vi && a.en === b.en;
  const text = ( key ) => { const m = words.match( new RegExp( '^  ' + key + ': (\\{.*?\\}),', 'm' ) ); return m ? JSON.parse( m[ 1 ] ) : null; };
  for ( const r of reg.regions ) {
    if ( ! ( r.members || [] ).length ) continue;
    const { regions, layers } = M.selectionOf( reg, r.id ), name = M.nameOf( reg, regions, layers ), title = M.nameOf( reg, regions, [ 'bone' ] );
    if ( ! same( r.label, name ) ) bad( `${ r.id }: the registry names it ${ r.label?.vi } / ${ r.label?.en }, the rule ${ name.vi } / ${ name.en }` );
    if ( ! same( text( `section_${ r.id }` ), name ) ) bad( `${ r.id }: js/i18n.js section_${ r.id } is not ${ name.vi } / ${ name.en }` );
    if ( ! same( text( `section_${ r.id }_short` ), title ) ) bad( `${ r.id }: js/i18n.js section_${ r.id }_short is not ${ title.vi } / ${ title.en }` );
  }
}

for ( const p of problems ) console.log( '  FAIL ' + p );
console.log( `${ members.length } layer regions checked against content/textbook_regions.json` );
console.log( 'TEXTBOOK REGIONS: ' + ( problems.length ? 'FAIL' : 'PASS' ) );
process.exit( problems.length ? 1 : 0 );
