// What is cartilage, and the one colour it has wherever it is drawn (2026-12-23, the person: "Make ligament and cartilage
// different colors"): nose, ear, larynx, ribs, the surfaces of the joints, a cut bone's joint surface, and the menisci,
// labra and discs that lie among the ligaments, in both looks. It was the light blue of the textbook's figures until the
// person saw it beside the blue highlight (2026-12-28: "Dont make the color of cartilage blue like the highlight"): a
// soft green now. Nothing else among bones and ligaments is green, in "Colour by bone" either: bone is cream, ligaments
// are white and joint capsules gray (tools/ligaments/tones.py; tests/tissue_colours.mjs). Change the colour here, once.
export const CARTILAGE_COLOUR = '#93CEB0';

// d: a part of a model list. Its layer says so (cartilage that is shown with the bones), or its class (cartilage that is
// shown with the ligaments: joint_cartilage, fibrocartilage); a cut view's parts are all of the class bone.
export const isCartilage = ( d ) => d?.layer === 'cartilage' || /cartilage$/.test( d?.class || '' ) || d?.id === 'bc_articular_cartilage';

// Landmarks on cartilage: lime, green and teal paint is hard to see on the green, and blue paint would make cartilage
// look like the highlight again. Such a landmark takes a colour of the palette that its part does not have yet
// (tools/landmark_levels/colours.py picks the colours by the same rule; this is for those it did not see). records: the
// landmarks of one part, each with its colour.
const hue = ( hex ) => {
  const [ r, g, b ] = [ 1, 3, 5 ].map( ( i ) => parseInt( hex.slice( i, i + 2 ), 16 ) ), most = Math.max( r, g, b ), span = most - Math.min( r, g, b );
  return ! span ? 0 : 60 * ( most === r ? ( ( g - b ) / span + 6 ) % 6 : most === g ? ( b - r ) / span + 2 : ( r - g ) / span + 4 );
};
export function clearOfCartilage( records, palette ) {
  const clear = palette.filter( ( c ) => hue( c ) < 75 || hue( c ) > 215 );
  for ( const r of records ) if ( ! clear.includes( r.colour ) ) r.colour = clear.find( ( c ) => ! records.some( ( o ) => o.colour === c ) ) || clear[ 0 ];
}
