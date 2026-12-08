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
  constructor( cards, facts, tips, sources ) {
    this.cards = indexById( cards?.cards );
    this.sources = indexById( sources?.sources );
    this.facts = indexById( facts?.facts );
    this.tips = tips?.parts || {};
    const muscles = Array.isArray( facts?.muscles ) ? facts.muscles : [];
    this.muscles = new Map( muscles.map( ( muscle ) => [ muscle.en, muscle ] ) );
    this.landmarksByPart = new Map();
    for ( const card of this.cards.values() ) {
      if ( card.type !== 'landmark' ) continue;
      if ( ! this.landmarksByPart.has( card.part ) ) this.landmarksByPart.set( card.part, [] );
      this.landmarksByPart.get( card.part ).push( card );
    }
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

  attachmentFacts( card, depth ) {
    return this.factLines( card, depth ).filter( ( fact ) => fact.kind === 'attachment' );
  }

  attachmentNames( card, depth ) {
    const names = new Set();
    for ( const { object } of this.attachmentFacts( card, depth ) ) {
      if ( ! object ) continue;
      const muscle = this.muscles.get( object.en );
      for ( const name of [ object.vi, object.en, muscle?.vi, ...( muscle?.vi_alt || [] ) ] ) {
        if ( name ) names.add( name );
      }
    }
    return [ ...names ];
  }

  // Keep each verified claim with the named site where it is filed.
  attachmentSites( cards, depth ) {
    return cards.filter( ( card ) => depth === 'all' || card.depth !== 'all' )
      .map( ( card ) => ( { card, facts: this.attachmentFacts( card, depth ) } ) )
      .filter( ( site ) => site.facts.length );
  }

  boneAttachments( part, depth ) {
    const sites = this.landmarksByPart.get( part ) || this.landmarksByPart.get( contentPartId( part ) ) || [];
    return this.attachmentSites( sites, depth );
  }

  containedAttachments( card, depth ) {
    const sites = [], seen = new Set( [ card.id ] );
    const visit = ( parent ) => {
      for ( const id of parent.contains || [] ) {
        if ( seen.has( id ) ) continue;
        seen.add( id );
        const child = this.cards.get( id );
        if ( ! child || ( child.depth === 'all' && depth !== 'all' ) ) continue;
        sites.push( child );
        visit( child );
      }
    };
    visit( card );
    return this.attachmentSites( sites, depth );
  }

  tipLines( card, crude, lang ) {
    const entry = card && this.tips[ card.id ];
    const checked = ( entry?.tips || [] ).filter( ( tip ) => tip.checked?.status === 'checked' && ! tip.fixed_line &&
      ( ! lang || ( ( ! tip.langs || tip.langs.includes( lang ) ) && tip.text?.[ lang ]?.trim() ) ) );
    const clean = checked.filter( ( tip ) => tip.rating === 'clean' );
    clean.sort( ( a, b ) => tipOrder.indexOf( a.kind ) - tipOrder.indexOf( b.kind ) );
    const twins = new Set( clean.map( ( tip ) => tip.id ) );
    const rated = crude ? checked.filter( ( tip ) =>
      ( tip.rating === 'crude' || tip.rating === 'cheeky' ) && twins.has( tip.twin ) ) : [];
    return { noRule: entry?.no_rule_line === true, tips: [ ...clean, ...rated ] };
  }
}

export async function loadSectionContent( section ) {
  // the tips' sources sit beside the section folder (content/sources.json)
  const sourcesUrl = section.sourcesUrl || section.tipsUrl?.replace( /[^/]+\/[^/]+$/, 'sources.json' );
  const files = await Promise.all( [ section.cardsUrl, section.factsUrl, section.tipsUrl, sourcesUrl ].map( read ) );
  return new SectionContent( ...files );
}
