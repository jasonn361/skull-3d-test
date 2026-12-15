// Section files and model-specific view and shading parameters.
import * as THREE from 'three';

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
};
const TOOTH_PALETTE = { incisor: '#F0EAD4', canine: '#FFCEAC', premolar: '#BDE8C4', molar: '#DDDFAA' };
const VAULT_IDS = [ 'frontal_bone', 'parietal_bone_l', 'parietal_bone_r', 'occipital_bone' ];

export const SKULL = {
  id: 'skull',
  labelKey: 'section_skull',
  default: true,
  legacyCases: true,
  boneOrder: [
    'frontal_bone', 'parietal_bone_r', 'parietal_bone_l', 'occipital_bone', 'temporal_bone_r', 'temporal_bone_l',
    'sphenoid_bone', 'ethmoid_bone',
    'nasal_bone_r', 'nasal_bone_l', 'lacrimal_bone_r', 'lacrimal_bone_l', 'zygomatic_bone_r', 'zygomatic_bone_l',
    'maxilla_r', 'maxilla_l', 'palatine_bone_r', 'palatine_bone_l', 'inferior_nasal_concha_r', 'inferior_nasal_concha_l',
    'vomer', 'mandible', 'hyoid_bone',
  ],
  classOrder: [ 'cranial', 'facial', 'hyoid', 'teeth_upper', 'teeth_lower' ],
  manifestUrl: 'models/manifest.json',
  levelUrl: ( level ) => 'models/skull_' + level + '.glb',
  treeUrl: 'content/skull/tree.json',
  // the skull pack (content/skull/, listed in content/packs.json): its cards, facts and real
  // memory tips, drawn by the same section card and tip box as every section (merge3 2026-12-08)
  tipsUrl: 'content/skull/tips.json',
  spreadUrl: 'content/skull_spread.json',
  cardsUrl: 'content/skull/cards.json',
  factsUrl: 'content/skull/facts.json',
  // the skull's landmarks (step 1, 2026-12-08: the sutures and the suture and skull points); a card
  // lies on every bone it touches, and the regions are kept one file per level (only the level in
  // use is read: models/skull/landmark_regions_<level>.json)
  landmarksUrl: 'models/skull/landmarks.json',
  questionsUrl: null,
  detailKey: 'skull.detail',
  guardKeys: { guard: 'skull.guard', risk: 'skull.risk' },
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
  features: [ 'landmarks' ],
  featureModules: [ new URL( './feat_landmarks.js', import.meta.url ).href ],
  // the skull's Relations cases run only with a pack (content/packs.json lists the section)
  caseModules: [ new URL( './cases_landmarks_skull.js', import.meta.url ).href, new URL( './cases_relations.js', import.meta.url ).href,
    new URL( './cases_review.js', import.meta.url ).href ],
  review: { skip_kinds: [], skip_ids: [] },
};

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
    focusFrame: 'part', phiClamp: SKULL.phiClamp, partView: {},
    focusFit: null, focusSphereFill: 0.6, focusMinRadius: 0, focusMinDistance: 0, focusMaxDistance: Infinity, framingCases: [],
    noMidtone: NO_PARTS, midline: NO_PARTS, midlineCurve: {}, face: NO_PARTS, side: NO_PARTS,
    sideFront: null, vault: NO_PARTS, vaultIds: [], openOut: NO_PARTS, mouth: null, mouthRoof: [], sutureOffset: {},
    palette: {}, toothPalette: null, levelTuning: LEVEL_TUNING, sutK: 0,
    features: [], caseModules: [], review: { skip_kinds: [], skip_ids: [] },
    ...options,
  };
}

export const LOWER_LIMB = createSection( 'lower_limb', {
  treeUrl: 'content/lower_limb/tree.json',
  tipsUrl: 'content/lower_limb/tips.json',
  spreadUrl: 'content/lower_limb_spread.json',
  cardsUrl: 'content/lower_limb/cards.json',
  factsUrl: 'content/lower_limb/facts.json',
  landmarksUrl: 'models/lower_limb/landmarks.json',
  namedLinesUrl: 'models/lower_limb/named_lines.json', // named anatomy lines drawn in ink (inner-lines.js)
  questionsUrl: 'content/lower_limb/questions.json',
  features: [ 'landmarks', 'review' ],
  featureModules: [ new URL( './feat_landmarks.js', import.meta.url ).href, new URL( './feat_review.js', import.meta.url ).href ],
  caseModules: [ new URL( './cases_landmarks.js', import.meta.url ).href, new URL( './cases_relations.js', import.meta.url ).href,
    new URL( './cases_spread_leg.js', import.meta.url ).href, new URL( './cases_review.js', import.meta.url ).href ],
  // skip_ids: questions two readers flagged on 2026-12-14 (a distractor that is part of the answer,
  // or a fill whose sentence names the blank); brief 03 step 9
  review: { skip_kinds: [ 'mcq.attachment', 'fill.attachment' ], skip_ids: [
      'mcq.identity:hip_bone.iliac_crest_outer_lip',
      'mcq.identity:hip_bone.iliac_crest_inner_lip',
      'mcq.identity:femur.linea_aspera',
      'mcq.identity:femur.linea_aspera_lateral_lip',
      'fill.identity:hip_bone.ischiopubic_ramus',
      'fill.identity:hip_bone.iliopubic_eminence',
      'fill.identity:hip_bone.anterior_gluteal_line',
      'fill.identity:patella.anterior_surface',
      'mcq.identity:talus.trochlea',
      'mcq.identity:talus.medial_malleolar_facet',
      'mcq.identity:talus.lateral_malleolar_facet',
      'fill.identity:tibia.medial_intercondylar_tubercle',
      'fill.identity:tibia.lateral_intercondylar_tubercle',
      'fill.identity:tibia.anterior_intercondylar_area',
      'fill.identity:tibia.posterior_intercondylar_area',
      'fill.identity:tibia.medial_border',
      'fill.identity:tibia.inferior_articular_surface',
      'fill.identity:tibia.malleolar_groove',
      'fill.identity:fibula.head_articular_facet',
      'fill.identity:fibula.malleolar_articular_facet',
      'fill.identity:talus.medial_malleolar_facet',
      'fill.identity:talus.lateral_malleolar_facet',
      'fill.identity:talus.navicular_articular_surface',
      'fill.identity:talus.talar_sulcus',
      'fill.identity:calcaneus.calcaneal_sulcus' ] },
  ghost: true,
  modelStrings: true,
  // a selected bone is framed by its own bounding sphere: 60 % of the free area's smaller half
  // size; a bone whose sphere is under 40 mm in radius is framed as if it were that big, so a
  // tarsal or a toe bone keeps its neighbours and its rail arrows in view (55 mm / 0.3 m left a
  // small bone a speck: the camera did not come in); the camera stays between 0.24 m and 2.4 m
  focusFit: 'sphere', focusSphereFill: 0.6, focusMinRadius: 0.04, focusMinDistance: 0.24, focusMaxDistance: 2.4,
  // the self-test frames these (a long bone, a tarsal, a toe bone) and measures them on screen
  framingCases: [ 'femur_r', 'navicular_r', 'proximal_phalanx_1_r' ],
} );

export const SECTIONS = [ SKULL, LOWER_LIMB ];

// The classic bootstrap in index.html uses the same precedence before starting downloads.
export function chooseSection( requested, saved, sections = SECTIONS ) {
  return sections.find( ( section ) => section.id === requested )
    || sections.find( ( section ) => section.id === saved )
    || sections.find( ( section ) => section.default )
    || sections[ 0 ];
}
