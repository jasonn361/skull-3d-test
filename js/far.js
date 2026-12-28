// The lines on the model step back with the distance (person, 2026-12-28: "The landmark lines should disappear when far
// away or zoomed out"): the ridges and folds drawn in ink (js/inner-lines.js), the borders of the painted landmarks and
// those that are lines themselves (js/regions.js, js/curves.js). The landmark that is picked keeps its line, the outlines
// of the parts, the colours and the names stay.
// What counts is how large the place itself stands on the screen, in CSS pixels to a metre of the body. The skull, the
// pelvis and the ribcage open with 1,400 to 3,400 of them on an iPad, a leg or an arm with 570 to 980, the whole body with 340
// to 450; zoomed out as far as it goes every one of them has 900 or less (1,140 on the largest).
import * as THREE from 'three';

export const GONE = 1000, WHOLE = 1600;   // no line up to here; from here on the lines as they are

// for a vertex shader that has uViewport (js/cel-material.js shared): 0 far off, 1 close by; w: gl_Position.w of the place
export const NEARNESS = /* glsl */ `
float nearness( float w ) { return smoothstep( ${ GONE.toFixed( 1 ) }, ${ WHOLE.toFixed( 1 ) }, projectionMatrix[ 1 ][ 1 ] * uViewport.y * 0.5 / max( w, 1e-6 ) ); }
`;

const at = new THREE.Vector3();
// the same for a ball round a point (world), taken where it comes nearest to the camera; high: the picture's height (CSS pixels)
export function nearness( camera, point, high, radius = 0 ) {
  const e = camera.projectionMatrix.elements, w = - at.copy( point ).applyMatrix4( camera.matrixWorldInverse ).z - radius;
  return e[ 15 ] ? 1 : w <= 0 ? 1 : THREE.MathUtils.smoothstep( e[ 5 ] * high * 0.5 / w, GONE, WHOLE );
}

// how far from the camera (metres into the picture) the last bit of a line shows
export function reach( camera, high ) {
  const e = camera.projectionMatrix.elements;
  return e[ 15 ] ? Infinity : e[ 5 ] * high * 0.5 / GONE;
}

// A material that fades among the solid ones: drawn in their turn (not after them, with the see-through ones), and to the
// dot as before where its alpha is 1
export const FADES = { blending: THREE.CustomBlending, blendSrc: THREE.SrcAlphaFactor, blendDst: THREE.OneMinusSrcAlphaFactor, blendSrcAlpha: THREE.OneFactor, blendDstAlpha: THREE.OneMinusSrcAlphaFactor };
