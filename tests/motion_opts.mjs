// Shared options of the motion checks (motion_attach, motion_visible, motion_clip, layers_move). They read shapes and
// matrices, never pixels, so once the model is in nothing more is drawn: in software drawing (the cloud) the pictures
// took most of the time. DRAW=1 draws them all the same.
// PART=1/3 takes every third muscle, starting with the first: one check can run as three processes at once.
export const noDraw = ( p ) => process.env.DRAW ? null : p.evaluate( () => { window.skullApp.viewer.renderer.render = () => {}; } );
const [ k, n ] = ( process.env.PART || '1/1' ).split( '/' ).map( Number );
if ( ! ( n >= 1 && k >= 1 && k <= n ) ) throw new Error( 'PART must be like 1/3, not ' + process.env.PART );
export const share = ( ids ) => ids.filter( ( id, i ) => i % n === k - 1 );
