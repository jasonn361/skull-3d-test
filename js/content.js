// Optional section content is loaded after the model's first frame.
async function read( url ) {
  if ( ! url ) return null;
  try {
    const response = await fetch( url, { cache: 'no-cache' } );
    return response.ok ? await response.json() : null;
  } catch { return null; }
}

export const contentPartId = ( id ) => id.replace( /_[rl]$/, '' );

export function modelPartId( id, parts ) {
  if ( parts.has( id ) ) return id;
  return [ id + '_r', id + '_l' ].find( ( candidate ) => parts.has( candidate ) );
}

const allowedFact = ( fact ) => fact?.status === 'cross_checked' || fact?.status === 'disputed';
const tipOrder = [ 'rule', 'name', 'analogy', 'do-it', 'clinical' ];
const indexById = ( rows ) => new Map( Array.isArray( rows ) ? rows.map( ( row ) => [ row.id, row ] ) : [] );

export class SectionContent {
  constructor( cards, facts, tips ) {
    this.cards = indexById( cards?.cards );
    this.facts = indexById( facts?.facts );
    this.tips = tips?.parts || {};
  }

  cardForPart( id, groupCards ) {
    return this.cards.get( id ) || this.cards.get( contentPartId( id ) ) || this.cards.get( groupCards?.get( id ) );
  }

  draftName( id, groupCards ) {
    const card = this.cardForPart( id, groupCards );
    return card?.type === 'group' ? card.names?.members_vi_draft === true : card?.names?.vi_draft === true;
  }

  sentences( card, depth ) {
    const { core = [], extra = [] } = card?.text || {};
    return ( depth === 'all' ? [ ...core, ...extra ] : core ).filter( ( row ) =>
      row.facts_in_text?.length && row.facts_in_text.every( ( id ) => allowedFact( this.facts.get( id ) ) ) );
  }

  factLines( card, depth ) {
    return ( card?.facts || [] ).map( ( id ) => this.facts.get( id ) ).filter( ( fact ) =>
      allowedFact( fact ) && ( depth === 'all' || fact.depth === 'core' ) );
  }

  tipLines( card, crude ) {
    const entry = card && this.tips[ card.id ];
    const checked = ( entry?.tips || [] ).filter( ( tip ) => tip.checked?.status === 'checked' && ! tip.fixed_line );
    const clean = checked.filter( ( tip ) => tip.rating === 'clean' );
    clean.sort( ( a, b ) => tipOrder.indexOf( a.kind ) - tipOrder.indexOf( b.kind ) );
    const twins = new Set( clean.map( ( tip ) => tip.id ) );
    const rated = crude ? checked.filter( ( tip ) =>
      ( tip.rating === 'crude' || tip.rating === 'cheeky' ) && twins.has( tip.twin ) ) : [];
    return { noRule: entry?.no_rule_line === true, tips: [ ...clean, ...rated ] };
  }
}

export async function loadSectionContent( section ) {
  const files = await Promise.all( [ section.cardsUrl, section.factsUrl, section.tipsUrl ].map( read ) );
  return new SectionContent( ...files );
}
