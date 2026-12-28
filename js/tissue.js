// What is cartilage, and the one colour it has wherever it is drawn (2026-12-23, the person: "Make ligament and cartilage
// different colors"): nose, ear, larynx, ribs, the surfaces of the joints, a cut bone's joint surface, and the menisci,
// labra and discs that lie among the ligaments. It is the light blue of the textbook's figures (VTT p. 27, 52, 195), in
// both looks. Nothing else among bones and ligaments is blue: bone is cream, ligaments are white and joint capsules gray
// (tools/ligaments/tones.py). Change the colour here, once.
export const CARTILAGE_COLOUR = '#87C7E0';

// In a cut ("See inside") the two kinds of cartilage lie side by side: a labrum on the cartilage of its socket, the rings of a
// disc on its end plates. Fibrocartilage is paler there, as in life: the same blue, half white.
export const FIBROCARTILAGE_COLOUR = '#BFDDE4';

// d: a part of a model list. Its layer says so (cartilage that is shown with the bones), or its class (cartilage that is
// shown with the ligaments: joint_cartilage, fibrocartilage); a cut view's parts are classed by the joint or the compartment
// that they belong to: there the part says it itself (tissue: cartilage, fibrocartilage).
export const isCartilage = ( d ) => d?.layer === 'cartilage' || /cartilage$/.test( d?.class || '' ) || /cartilage$/.test( d?.tissue || '' );
export const cartilageColour = ( d ) => ( d.tissue === 'fibrocartilage' ? FIBROCARTILAGE_COLOUR : CARTILAGE_COLOUR );

// Landmarks on cartilage: blue and teal paint is hard to see on the blue. Such a landmark takes a colour of the palette
// that its part does not have yet. records: the landmarks of one part, each with its colour.
const hue = ( hex ) => {
  const [ r, g, b ] = [ 1, 3, 5 ].map( ( i ) => parseInt( hex.slice( i, i + 2 ), 16 ) ), most = Math.max( r, g, b ), span = most - Math.min( r, g, b );
  return ! span ? 0 : 60 * ( most === r ? ( ( g - b ) / span + 6 ) % 6 : most === g ? ( b - r ) / span + 2 : ( r - g ) / span + 4 );
};
export function clearOfBlue( records, palette ) {
  const clear = palette.filter( ( c ) => hue( c ) < 165 || hue( c ) > 220 );
  for ( const r of records ) if ( ! clear.includes( r.colour ) ) r.colour = clear.find( ( c ) => ! records.some( ( o ) => o.colour === c ) ) || clear[ 0 ];
}
