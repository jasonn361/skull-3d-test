// Section files and model-specific view and shading parameters.
import * as THREE from 'three';
import { addSectionText } from './i18n.js';

const PI = Math.PI;
export const POLE = 0.02;
// The model's face is pitched about 5.3 degrees down. Porion (0, 1.579, -0.004) and
// orbitale (0, 1.5735, 0.055), metres in this file's space, were measured by ray casting
// (the rendered pictures use the same landmarks). All views are built in the
// Frankfurt frame: its "up" is the camera's up, so the skull stands upright on screen
// and turns about its own vertical axis.
const FRANKFURT_FRONT = new THREE.Vector3( 0, 1.5735 - 1.579, 0.055 + 0.004 ).normalize();
const FRANKFURT_UP = new THREE.Vector3( 1, 0, 0 ).cross( FRANKFURT_FRONT ).normalize().negate();
// Camera directions as spherical angles in the Frankfurt frame (theta from anterior
// towards +X, phi from superior). Anterior is +Z, superior +Y, anatomical right -X.
const VIEWS = {
  // three-quarter view from the front-right, 12 degrees above the Frankfurt horizontal
  home: { theta: - 0.7, phi: PI / 2 - THREE.MathUtils.degToRad( 12 ) },
  front: { theta: 0, phi: PI / 2 },
  back: { theta: PI, phi: PI / 2 },
  right: { theta: - PI / 2, phi: PI / 2 }, // camera on the skull's own right
  left: { theta: PI / 2, phi: PI / 2 },
  top: { theta: PI, phi: POLE }, // from above, face towards the top of the screen
  below: { theta: 0, phi: PI - POLE }, // from below, face towards the top of the screen
};

// Parts that sit inside the skull are best seen from a fixed side.
const PART_VIEW = { sphenoid_bone: 'below', vomer: 'below', palatine_bone_l: 'below', palatine_bone_r: 'below', ethmoid_bone: 'front' };

// Small parts never take the directional mid-tone (a terminator crawling over a small bone
// while the model turns only distracts); teeth neither (they have their own glint). The nasal
// bones do: their shape normal runs on into that of the maxillae beside them, so without it
// the nose bridge stood out as a stark light patch edged by the bone border.
const NO_MIDTONE = /^(hyoid_bone|lacrimal_bone_[lr])$/;
// Paired bones that meet their partner at the midline: that suture is drawn from the exact
// midline plane (the same at every level), not from the baked distance.
const MIDLINE = /^(nasal_bone_[lr]|parietal_bone_[lr]|maxilla_[lr]|palatine_bone_[lr])$/;
// The sagittal suture is serrated and wanders up to about 3 mm off the plane x = 0 (to the
// right at the front): the parietals draw it along a smooth curve x = c0 + c1 z + c2 z^2
// (metres, model space), fitted to the outer-surface contact of the two parietals on the full
// level (the median of every 8 mm, rms 1 mm, the serrations). Their baked z no longer counts
// the partner, so the coarse levels draw no shards there.
const MIDLINE_CURVE = { parietal_bone_l: [ - 0.00179, - 0.0525, - 0.364 ], parietal_bone_r: [ - 0.00179, - 0.0525, - 0.364 ] };
// The front of the face: where the shape normal faces forward it is an outer surface, never a
// hollow (the cracks between the maxillae below the nose and at the nasion baked low cavity values)
const FACE = /^(frontal_bone|nasal_bone_[lr]|maxilla_[lr])$/;
// The bones of the temporal fossa: its outward-facing side above the zygomatic arch is never a hollow.
const SIDE = /^(frontal_bone|parietal_bone_[lr]|temporal_bone_[lr]|sphenoid_bone|zygomatic_bone_[lr])$/;
// The temporal squama laps over the parietal and the sphenoid's greater wing: at its visible
// edge the bones are up to about 0.8 mm apart, so the temporal counts a wider gap as contact.
const SUT_OFF_K = { temporal_bone_l: 2, temporal_bone_r: 2 };
// The vault: its inner face reads as the inside of the braincase (cavity tone) everywhere.
const VAULT = /^(parietal_bone_[lr]|frontal_bone|occipital_bone)$/;
// and the outer face of the parietals and the occipital is never a hollow
const OPEN_OUT = /^(parietal_bone_[lr]|occipital_bone)$/;

// At Low one coarse triangle often spans a whole serrated suture (the bones overlap there in a
// band a few mm wide): a slightly stricter rise filter keeps the suture a line instead of a row
// of filled grey shards. (The worst case, the sagittal suture, is now drawn from its curve; a
// stricter filter and a smaller contact gap at Low also erased most of the squamous suture.)
// 2026-12-07.9: 0.6 at every level: zoomed in, the looser filter let suture lines spread into dark
// brown wedges over coarse triangles (the owner's photo); real borders still keep their line
const LEVEL_TUNING = {
  uSutRise: { low: 0.6, medium: 0.6, full: 0.6 },
  uSutOffMm: { low: 0.4, medium: 0.4, full: 0.4 },
};

// parts around the mouth whose baked shadows count on the mandible being there (the palate,
// and the cranial base round the mandible's fossae and the infratemporal fossae)
const MOUTH_ROOF = [ 'maxilla_l', 'maxilla_r', 'palatine_bone_l', 'palatine_bone_r', 'vomer',
  'sphenoid_bone', 'temporal_bone_l', 'temporal_bone_r', 'zygomatic_bone_l', 'zygomatic_bone_r', 'occipital_bone' ];
const FIT_RADIUS = 0.112; // metres; half the skull's height plus a small margin
const FIT_RADIUS_H = 0.092; // half its width as seen from the usual angles
const FIT_FILL = 0.86; // share of the free area the skull may take
const HOME_FILL = 0.8; // home view: the skull's outline fills this share of the free area
const CUT_FILL = 0.77; // the same for a cut view, whose free area begins under its Close button: its lower end stays clear of the hint
const FOCUS_FILL = 0.9; // a part picked from the list (or select=): the whole skull still fits
const FOCUS_FILL_SMALL = 0.96; // teeth and other small parts
const MIN_DISTANCE = 0.12; // metres: how close the camera may come to the point it turns about

// "Colour by bone" palette, chosen in OKLCH: one lightness for the bones (L 0.80; the
// frontal, a butter yellow, L 0.855, because a yellow of the same L looks duller) and a
// moderate chroma (0.085), so no bone shouts louder than another; bones that touch are at
// least about 50 degrees apart in hue (sphenoid and parietal 70, most 90 or more); no hue
// between 168 and 272 degrees (clear of the old selection cyan; the selection is now an blue
// outline, chroma 0.17, twice that of any colour here, see viewer.js SEL_COLOR). Teeth: four
// soft colours, lighter (L 0.89; incisors near-white ivory, L 0.935), none shared with the
// bone they sit in. Shade and line tones are derived from each colour; the cavity tone is
// one shared neutral (see viewer.js).
const PALETTE = {
  frontal_bone: '#E6CD8A', parietal_bone: '#BEB4F1', occipital_bone: '#96CEA1', temporal_bone: '#EBAE8D',
  sphenoid_bone: '#EDA7B9', ethmoid_bone: '#B6C688', zygomatic_bone: '#8DCFAB', maxilla: '#BEB4F1',
  nasal_bone: '#E6A8CA', lacrimal_bone: '#EEAC94', palatine_bone: '#E7B186', inferior_nasal_concha: '#E8A8C5',
  vomer: '#96CEA1', mandible: '#E1A9D4', hyoid_bone: '#E7B186',
  malleus: '#BEB4F1', incus: '#E6CD8A', stapes: '#E6A8CA', // (inside the temporal bone, beside no other)
};
const TOOTH_PALETTE = { incisor: '#F0EAD4', canine: '#FFCEAC', premolar: '#BDE8C4', molar: '#DDDFAA' };
const VAULT_IDS = [ 'frontal_bone', 'parietal_bone_l', 'parietal_bone_r', 'occipital_bone' ];

// The skull's own code (brief 06 B1: profile "skull" in content/registry.json): its frame, views,
// shading rules and colours. Where its files are, its features and its cases come from the registry.
const SKULL_PROFILE = {
  legacyCases: true,
  boneOrder: [
    'frontal_bone', 'parietal_bone_r', 'parietal_bone_l', 'occipital_bone', 'temporal_bone_r', 'temporal_bone_l',
    'sphenoid_bone', 'ethmoid_bone',
    'nasal_bone_r', 'nasal_bone_l', 'lacrimal_bone_r', 'lacrimal_bone_l', 'zygomatic_bone_r', 'zygomatic_bone_l',
    'maxilla_r', 'maxilla_l', 'palatine_bone_r', 'palatine_bone_l', 'inferior_nasal_concha_r', 'inferior_nasal_concha_l',
    'vomer', 'mandible', 'hyoid_bone',
  ],
  classOrder: [ 'cranial', 'facial', 'hyoid', 'teeth_upper', 'teeth_lower' ],
  frame: FRANKFURT_UP,
  views: VIEWS,
  fitRadius: FIT_RADIUS,
  fitRadiusH: FIT_RADIUS_H,
  fitFill: FIT_FILL,
  homeFill: HOME_FILL,
  focusFill: FOCUS_FILL,
  focusFillSmall: FOCUS_FILL_SMALL,
  minDistance: MIN_DISTANCE,
  maxDistance: 2.4,
  smallPartRule: ( part ) => part.material === 'tooth' || ( part.triangles?.full || 0 ) < 2500,
  focusFrame: 'model',
  phiClamp: [ PI / 2 - 0.6, PI / 2 + 0.3 ],
  partView: PART_VIEW,
  noMidtone: NO_MIDTONE,
  midline: MIDLINE,
  midlineCurve: MIDLINE_CURVE,
  face: FACE,
  side: SIDE,
  sideFront: 'frontal_bone',
  vault: VAULT,
  vaultIds: VAULT_IDS,
  openOut: OPEN_OUT,
  mouth: 'mandible',
  mouthRoof: MOUTH_ROOF,
  sutureOffset: SUT_OFF_K,
  palette: PALETTE,
  toothPalette: TOOTH_PALETTE,
  levelTuning: LEVEL_TUNING,
  sutK: 0.9,
};

// The fixed tables a region names in the registry. A new region needs a new line here only
// when it brings a new kind of feature, case file or shading.
const PROFILES = { skull: SKULL_PROFILE };
const FEATURE_MODULES = {
  landmarks: new URL( './feat_landmarks.js', import.meta.url ).href,
  review: new URL( './feat_review.js', import.meta.url ).href,
};
const CASE_MODULES = {
  landmarks_skull: new URL( './cases_landmarks_skull.js', import.meta.url ).href,
  landmarks: new URL( './cases_landmarks.js', import.meta.url ).href,
  relations: new URL( './cases_relations.js', import.meta.url ).href,
  spread_leg: new URL( './cases_spread_leg.js', import.meta.url ).href,
  spread_spine: new URL( './cases_spread_spine.js', import.meta.url ).href,
  spread_thorax: new URL( './cases_spread_thorax.js', import.meta.url ).href,
  spread_trunk: new URL( './cases_spread_trunk.js', import.meta.url ).href,
  review: new URL( './cases_review.js', import.meta.url ).href,
};
// the numbers and lists a registry region may set under view (anything else there is ignored)
const VIEW_KEYS = [ 'fitRadius', 'fitRadiusH', 'fitFill', 'homeFill', 'focusFill', 'focusFillSmall', 'minDistance', 'maxDistance',
  'focusFrame', 'focusFit', 'focusSphereFill', 'focusMinRadius', 'focusMinDistance', 'focusMaxDistance', 'framingCases', 'partView', 'partBox' ];

const NO_PARTS = /(?!)/;

// A section can start with only a manifest and a model. Optional data and UI are opt-in.
export function createSection( id, options = {} ) {
  return {
    id, labelKey: 'section_' + id, default: false,
    manifestUrl: `models/${ id }/manifest.json`,
    levelUrl: ( level ) => `models/${ id }/${ id }_${ level }.glb`,
    treeUrl: null, tipsUrl: null, cardsUrl: null, factsUrl: null,
    landmarksUrl: null, questionsUrl: null, spreadUrl: null,
    detailKey: id + '.detail', guardKeys: { guard: id + '.guard', risk: id + '.risk' },
    frame: new THREE.Vector3( 0, 1, 0 ), views: VIEWS,
    fitRadius: null, fitRadiusH: null, fitFill: FIT_FILL,
    homeFill: HOME_FILL, focusFill: FOCUS_FILL, focusFillSmall: FOCUS_FILL_SMALL,
    minDistance: MIN_DISTANCE, maxDistance: 2.4,
    smallPartRule: ( part ) => part.bbox && Math.hypot( ...part.bbox.max.map( ( max, i ) => max - part.bbox.min[ i ] ) ) < 0.06,
    focusFrame: 'part', phiClamp: SKULL_PROFILE.phiClamp, partView: {}, partBox: {},
    focusFit: null, focusSphereFill: 0.6, focusMinRadius: 0, focusMinDistance: 0, focusMaxDistance: Infinity, framingCases: [],
    noMidtone: NO_PARTS, midline: NO_PARTS, midlineCurve: {}, face: NO_PARTS, side: NO_PARTS,
    sideFront: null, vault: NO_PARTS, vaultIds: [], openOut: NO_PARTS, mouth: null, mouthRoof: [], sutureOffset: {},
    palette: {}, toothPalette: null, levelTuning: LEVEL_TUNING, sutK: 0,
    features: [], caseModules: [], review: { skip_kinds: [], skip_ids: [] }, layers: [ 'bone' ],
    ...options,
  };
}

// brief 07: the packed twin of a model file, unless the address asks for the plain ones
export const plainModels = () => typeof location !== 'undefined' && new URLSearchParams( location.search ).get( 'models' ) === 'plain';
export const packedName = ( url ) => ( plainModels() ? url : url.replace( /\.glb$/, '.mo.glb' ) );

// One region of content/registry.json as a section: the rule paths unless the region names its own.
// regions: the registry's regions (a region with members finds them there).
// alone: the region's own files only (a member of a view, its notes), without what its registry entry says comes "with" it.
export function sectionFromRegion( region, regions = REGISTRY.regions, alone = false ) {
  if ( Array.isArray( region.members ) && region.members.length ) return joinedSection( region, regions );
  // (2026-12-22, the ear bones) registry "with": member regions that belong to a region's own bones but have files of
  // their own. The region opened by itself brings them, joined as in any view; its id, name and stored settings stay
  const own = alone ? [] : ( region.with || [] ).filter( ( id ) => regions.some( ( r ) => r.id === id && r.status === 'member' ) );
  if ( own.length ) {
    const section = joinedSection( { ...region, members: [ region.id, ...own ] }, regions );
    section.base = true; // (a region of the picker, not a view made of regions)
    section.default = !! region.default;
    delete section.titleKey;
    return section;
  }
  const id = region.id, content = `content/${ id }/`;
  const options = { ...( PROFILES[ region.profile ] || {} ) };
  const read = region.read || [];
  for ( const name of [ 'tree', 'tips', 'cards', 'facts', 'questions' ] ) if ( read.includes( name ) ) options[ name + 'Url' ] = content + name + '.json';
  if ( region.manifest ) options.manifestUrl = region.manifest;
  if ( region.levels ) options.levelUrl = ( level ) => region.levels.replace( '{level}', level );
  if ( region.spread ) options.spreadUrl = `content/${ id }_spread.json`;
  if ( region.landmarks ) options.landmarksUrl = `models/${ id }/landmarks.json`;
  if ( region.named_lines ) options.namedLinesUrl = `models/${ id }/named_lines.json`;
  // inner lines baked from the detailed model (tools/baked_lines/bake.py), the same on every level
  if ( region.baked_lines ) options.bakedLinesUrl = `models/${ id }/baked_lines.json`;
  options.features = [ ...( region.features || [] ) ];
  options.featureModules = options.features.map( ( name ) => FEATURE_MODULES[ name ] ).filter( Boolean );
  options.caseModules = ( region.cases || [] ).map( ( name ) => CASE_MODULES[ name ] ).filter( Boolean );
  if ( region.review ) options.review = { skip_kinds: [ ...( region.review.skip_kinds || [] ) ], skip_ids: [ ...( region.review.skip_ids || [] ) ] };
  // (the spine: "neighbours" = the ghost file holds the neighbouring bones as they stand, not a mirror of the region)
  if ( region.ghost ) options.ghost = region.ghost === 'neighbours' ? 'neighbours' : true;
  // brief 07: the region's models also come packed (.mo.glb beside each .glb); ?models=plain keeps the plain ones
  if ( region.packed ) {
    options.packed = true;
    const plainUrl = options.levelUrl || ( ( level ) => `models/${ id }/${ id }_${ level }.glb` );
    options.levelUrl = ( level ) => packedName( plainUrl( level ) );
  }
  // the leg's own texts (true) or only a limb's view names ("views": the arm)
  // the inside of bone ("spread_off"): its layers sit one inside the other and its pieces stand apart already, so there
  // is no spread at all there (no spread on a tap, no "Spread apart" button; the iPad spread check leaves it out)
  if ( region.spread_off ) { options.spreadOnSelect = false; options.noSpread = true; }
  // its layers lie inside one another, so a picked layer is shown in its colours with the rest grey (no see-through
  // blue layer, which would cover the whole cut face): the owner found the outline alone did not show a layer
  if ( region.select_focus ) options.selectFocus = true;
  // a cut view: the parts whose cards open it, and the region to go back to
  // (it opens facing the cut, as a textbook figure is drawn)
  if ( Array.isArray( region.cut_of ) ) { options.cutOf = region.cut_of; options.cutHome = region.cut_home || null; options.movedParts = region.moved_parts || null; options.views = { ...( options.views || VIEWS ), home: ( options.views || VIEWS ).front }; options.homeFill = CUT_FILL; }
  if ( region.model_strings ) options.modelStrings = region.model_strings === 'views' ? 'views' : true;
  // its layers (content/layers.json ids): two or more give the Parts panel its layer buttons
  if ( Array.isArray( region.layers ) && region.layers.length ) options.layers = [ ...region.layers ];
  for ( const key of VIEW_KEYS ) if ( region.view && key in region.view ) options[ key ] = region.view[ key ];
  const section = createSection( id, options );
  section.default = !! region.default;
  section.status = region.status;
  if ( Array.isArray( region.was ) ) section.was = [ ...region.was ];
  if ( Array.isArray( region.layer_of ) ) section.layerOf = [ ...region.layer_of ];
  // (the regions whose bones its muscles' Plays move or move on: joinedSection)
  if ( region.bones_with ) section.playsWith = [ ...new Set( [ ...region.bones_with, ...( region.bones_mirror || [] ) ] ) ];
  section.label = region.label;
  // a cut view ("See inside") is named by its registry label, so that a new cut needs no line in js/i18n.js
  if ( region.cut_of && region.label && typeof region.label === 'object' ) addSectionText( section.labelKey, region.label );
  return section;
}

// (2026-12-17, soft tissue: a member may also be a region with status "member": shown only inside a view, never in
// the picker; the leg's muscles inside "Chi dưới + cơ")
// Brief 64: a region made of other ready regions (registry "members": the trunk view = the spine and the
// ribcage). Every file address is the list of its members' addresses (js/joined.js joins them in the page);
// its own is only its ghost (ghost_model: the neighbours of the whole, so nothing is drawn twice). Its
// features, cases, view and review come from its own registry entry, as any region's.
function joinedSection( region, regions ) {
  // (2026-12-19) a member layer whose muscles move the bones of another region brings those bones (registry
  // "bones_with"): the arm's shoulder-girdle muscles turn the clavicle on the manubrium, so without the ribcage the
  // whole arm moved as one block. (2026-12-21, the person: "Only during Play") those bones are models only: they load
  // hidden (not drawn, counted, picked, framed, listed; none of their cards, questions, landmarks or spread joins the
  // view) and a muscle's Play shows the ones it moves or moves on (js/muscle_motion.js), so the view looks as before
  // (2026-12-22) Muscles shown without the bones layer turn on the same bones. Without them the biceps took the whole leg
  // along where arm and leg were both shown, and the ligaments, nerves and vessels stood still. Those bones (js/mix.js
  // play_bones) load too, but only the Play knows them (js/joined.js playParts): they are never drawn and are no part of the
  // view, so its lists, notes, search, relations and review are what they were
  const ids = [ ...region.members ], entry = ( id ) => regions.find( ( r ) => r.id === id ) || {};
  const hasBones = ids.some( ( id ) => entry( id ).status === 'ready' );
  const playBones = ! hasBones && ids.some( ( id ) => entry( id ).motions ) ? ( region.play_bones || [] ).filter( ( id ) => ! ids.includes( id ) ) : [];
  const auxIds = [ ...playBones ], plays = hasBones || playBones.length > 0;
  for ( const id of plays ? [ ...ids ] : [] ) for ( const w of entry( id ).bones_with || [] ) {
    const b = regions.find( ( r ) => r.id === w );
    if ( b && b.status === 'ready' && ! b.members && ! ids.includes( w ) && ! auxIds.includes( w ) ) auxIds.push( w );
  }
  const asSection = ( list ) => list.map( ( id ) => regions.find( ( r ) => r.id === id && ( r.status === 'ready' || r.status === 'member' ) && ! r.members ) )
    .filter( Boolean ).map( ( r ) => sectionFromRegion( r, regions, true ) );
  const members = asSection( ids ), aux = asSection( auxIds );
  const all = ( key ) => ( members.every( ( s ) => s[ key ] ) ? members.map( ( s ) => s[ key ] ) : null );
  // (2026-12-19: the skull with its larynx cartilages, neck muscles... is a view of members; it keeps the skull's own
  // look and frame, its profile: the profile of the first member that has one)
  const prof = region.members.map( ( id ) => regions.find( ( r ) => r.id === id )?.profile ).find( ( p ) => p && PROFILES[ p ] );
  const options = { ...( prof ? PROFILES[ prof ] : {} ), members };
  options.manifestUrl = [ ...members, ...aux ].map( ( s ) => s.manifestUrl );
  options.levelUrl = ( level ) => [ ...members, ...aux ].map( ( s ) => s.levelUrl( level ) );
  if ( aux.length ) options.auxMembers = aux;
  if ( playBones.length ) options.playBones = playBones;
  // (2026-12-22) registry "bones_mirror": regions modelled on the right side only, whose bones the layer's left muscles
  // move too (the back's left muscles and the arm): their left twins are made from the right ones (js/joined.js)
  const twins = [ ...new Set( ( plays ? ids : [] ).flatMap( ( id ) => entry( id ).bones_mirror || [] ) ) ].filter( ( id ) => [ ...members, ...aux ].some( ( s ) => s.id === id ) );
  if ( twins.length ) options.auxMirror = twins;
  for ( const key of [ 'treeUrl', 'tipsUrl', 'cardsUrl', 'factsUrl', 'questionsUrl', 'spreadUrl', 'landmarksUrl' ] ) options[ key ] = all( key );
  // the leg + pelvis view (2026-12-17): the named lines of the members that have them; the leg's own texts; and
  // its own parts tree where the members' trees would show a shared bone twice
  const lines = members.filter( ( s ) => s.namedLinesUrl ).map( ( s ) => s.namedLinesUrl );
  if ( lines.length ) options.namedLinesUrl = lines.length > 1 ? lines : lines[ 0 ];
  const baked = members.filter( ( s ) => s.bakedLinesUrl ).map( ( s ) => s.bakedLinesUrl );
  if ( baked.length ) options.bakedLinesUrl = baked.length > 1 ? baked : baked[ 0 ];
  const strings = members.find( ( s ) => s.modelStrings )?.modelStrings;
  if ( strings ) options.modelStrings = strings;
  if ( region.tree ) options.treeUrl = region.tree;
  // (soft tissue, 2026-12-17: the muscles' actions, played on a muscle's card: js/motion_ui.js)
  if ( region.motions ) options.motionsUrl = region.motions;
  options.sourcesUrl = 'content/sources.json';
  // (person 2026-12-19, "a bunch of different skull variations ... the skull has completely different color for each
  // of its part" with several regions picked) the members' own colours and shading rules come along: the skull's
  // "colour by bone" palette, its teeth colours, its suture shading; a view of several regions drew the skull with the
  // raw model colours and no suture rule, so it looked like another skull. Every one of these is keyed by part id.
  const own = [ ...members, ...( hasBones ? aux : [] ) ].filter( ( s ) => s.toothPalette || Object.keys( s.palette || {} ).length );
  if ( own.length ) {
    options.palette = Object.assign( {}, ...own.map( ( s ) => s.palette ) );
    options.toothPalette = own.find( ( s ) => s.toothPalette )?.toothPalette || null;
    options.sutureOffset = Object.assign( {}, ...own.map( ( s ) => s.sutureOffset || {} ) );
    const nm = own.map( ( s ) => s.noMidtone ).filter( ( r ) => r instanceof RegExp );
    if ( nm.length ) options.noMidtone = new RegExp( nm.map( ( r ) => '(?:' + r.source + ')' ).join( '|' ) );
    options.sutK = Math.max( ...own.map( ( s ) => s.sutK || 0 ) );
  }
  options.packed = [ ...members, ...( hasBones ? aux : [] ) ].every( ( s ) => s.packed );
  options.features = [ ...( region.features || [] ) ];
  options.featureModules = options.features.map( ( name ) => FEATURE_MODULES[ name ] ).filter( Boolean );
  options.caseModules = ( region.cases || [] ).map( ( name ) => CASE_MODULES[ name ] ).filter( Boolean );
  if ( region.review ) options.review = { skip_kinds: [ ...( region.review.skip_kinds || [] ) ], skip_ids: [ ...( region.review.skip_ids || [] ) ] };
  if ( region.ghost_model?.file ) { options.ghost = 'neighbours'; options.ghostModel = { mirror: 'x', mirror_x: 0, ...region.ghost_model }; }
  if ( Array.isArray( region.layers ) && region.layers.length ) options.layers = [ ...region.layers ];
  for ( const key of VIEW_KEYS ) if ( region.view && key in region.view ) options[ key ] = region.view[ key ];
  const section = createSection( region.id, options );
  section.status = region.status;
  section.label = region.label;
  section.titleKey = section.labelKey + '_short'; // the title button's short name (js/i18n.js)
  // a choice of the region and layer picker (js/mix.js): its name is made from its regions and layers. The button
  // over the parts list names its regions only: the layers stand right under it, each with its own tick (with them
  // in the name too, three regions and three layers took five lines of the 260 px list)
  if ( region.mix ) { section.mix = true; addSectionText( section.labelKey, region.label ); addSectionText( section.titleKey, region.title || region.label ); }
  return section;
}

// the region a part of a section belongs to (a member's id in a region with members; the manifest's
// joined members list says which); and whether a section shows a region's parts (itself or a member)
export function homeOf( section, partId, manifest ) {
  for ( const m of manifest?.members || [] ) if ( m.parts.includes( partId ) ) return m.id;
  return section.id;
}
// (2026-12-19, the textbook region split: a member whose parts were filed under another member before, the trunk
// muscles now in back_muscles, thorax_muscles, pelvic_muscles, names that id in its registry "was": notes made then
// carry it, and they stay with the parts)
export const holds = ( section, id ) => id === section.id || ( section.was || [] ).includes( id ) || ( section.members || [] ).some( ( m ) => m.id === id || ( m.was || [] ).includes( id ) );
// an old member id -> the member that holds its first parts now (a whole-region notes entry, its label pages)
export function secAlias( sec ) {
  for ( const r of REGISTRY.regions || [] ) if ( Array.isArray( r.was ) && r.was.includes( sec ) && ! REGISTRY.regions.some( ( x ) => x.id === sec ) ) return r.id;
  return sec;
}

// The registry as the boot script in index.html read it (the block tools/make_registry_block.py writes).
export const REGISTRY = ( typeof window !== 'undefined' && window.__skull?.registry ) || { regions: [] };

export const SECTIONS = REGISTRY.regions.filter( ( region ) => region.status === 'ready' ).map( ( region ) => sectionFromRegion( region ) );

// A section by its id: a ready one, or a choice of the region and layer picker ("mix-skull--bone-nerve", js/mix.js),
// made on first use (null: none).
export function sectionById( id ) {
  const M = typeof window !== 'undefined' ? window.SkullMix : null;
  id = M?.canon( REGISTRY, id ) ?? id;
  let entry = SECTIONS.find( ( e ) => e.id === id );
  if ( entry ) return entry;
  if ( ! M?.ensure( REGISTRY, id ) ) return null;
  const region = REGISTRY.regions.find( ( r ) => r.id === id );
  entry = region ? sectionFromRegion( region ) : null;
  if ( entry ) SECTIONS.push( entry );
  return entry;
}
// The section that shows a layer's own region (the head's nerves, the arm's ligaments: "member" regions with
// "layer_of"): the choice in view (its id) with that layer added when the region it belongs to is part of it, else
// that region with its bones and that layer. Null: no such region.
export function sectionWithLayer( sec, current = null ) {
  const M = typeof window !== 'undefined' ? window.SkullMix : null;
  const r = REGISTRY.regions.find( ( x ) => x.id === sec );
  if ( ! M || ! r?.layer_of?.length || ! r.layers?.length ) return null;
  const now = current ? M.selectionOf( REGISTRY, current ) : null;
  const near = !! now && r.layer_of.some( ( id ) => now.regions.includes( id ) );
  const id = M.resolve( REGISTRY, near ? now.regions : [ r.layer_of[ 0 ] ], [ ...new Set( [ ...( near ? now.layers : [ 'bone' ] ), ...r.layers ] ) ] );
  return id ? sectionById( id ) : null;
}

// The skull: the registry's when the page has one, else its profile alone (the device test page).
export const SKULL = SECTIONS.find( ( section ) => section.id === 'skull' ) || createSection( 'skull', { ...SKULL_PROFILE, default: true } );

// The classic bootstrap in index.html uses the same precedence before starting downloads.
export function chooseSection( requested, saved, sections = SECTIONS ) {
  return sections.find( ( section ) => section.id === requested )
    || sections.find( ( section ) => section.id === saved )
    || sections.find( ( section ) => section.default )
    || sections[ 0 ];
}
