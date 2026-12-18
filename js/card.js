// The section card reuses the original card frame and part actions.
import { getLang, nameOf, t } from './i18n.js';
import { $, renderCard } from './ui.js';
import { renderLatin } from './content.js';
import { renderAka } from './content.js';
import { draftBadge, factBadge, tipBox } from './tips_view.js';

function element( type, className, text ) {
  const el = document.createElement( type );
  if ( className ) el.className = className;
  if ( text ) el.textContent = text;
  return el;
}

function button( text, className ) {
  const el = element( 'button', className, text );
  el.type = 'button';
  return el;
}

// the Draft mark is for the authors (?dev=1); the student never sees it
function addDraft( el ) {
  const badge = draftBadge();
  if ( badge ) el.append( ' ', badge );
}

// the tabs' fixed order, whatever order their features arrive in
const TAB_ORDER = [ 'overview', 'landmarks', 'relations', 'questions' ];

export class SectionCard {
  constructor( { onSetting, onLayout } ) {
    this.onSetting = onSetting;
    this.onLayout = onLayout;
    this.onAttachmentSite = null;
    // set by the Relations feature: ( part, depth ) -> the Overview's one-line summary, or null
    this.relationSummary = null;
    this.groups = new Map();
    this.content = null;
    this.group = null;
    this.context = null;
    this.active = 'overview';
    this.tabs = new Map();
    this.card = $( 'card' );
    this.card.classList.add( 'section-card' );
    this.body = $( 'card-body' );
    this.actions = this.card.querySelector( '.card-actions' );
    this.metadata = $( 'card-facts' );
    this.tabList = element( 'div' );
    this.tabList.id = 'card-tabs';
    this.tabList.setAttribute( 'role', 'tablist' );
    this.tabList.hidden = true;
    this.body.before( this.tabList );
    this.addTab( 'overview', 'tab_overview', ( panel, context ) => this.renderOverview( panel, context ) );
    this.tabList.addEventListener( 'keydown', ( event ) => {
      const step = event.key === 'ArrowLeft' ? -1 : event.key === 'ArrowRight' ? 1 : 0;
      if ( ! step ) return;
      const ids = [ ...this.tabs.keys() ];
      const next = ids[ ( ids.indexOf( this.active ) + step + ids.length ) % ids.length ];
      event.preventDefault();
      this.showTab( next );
      this.tabs.get( next ).tab.focus();
    } );
  }

  // options.count( context ): a small number after the tab's label (null: none)
  addTab( id, labelKey, render, options = {} ) {
    if ( this.tabs.has( id ) ) return;
    const tab = button();
    const panel = element( 'section' );
    tab.id = 'card-tab-' + id;
    panel.id = 'card-panel-' + id;
    tab.setAttribute( 'role', 'tab' );
    tab.setAttribute( 'aria-controls', panel.id );
    panel.setAttribute( 'role', 'tabpanel' );
    panel.setAttribute( 'aria-labelledby', tab.id );
    tab.addEventListener( 'click', () => this.showTab( id ) );
    panel.hidden = true;
    this.tabList.append( tab );
    this.body.append( panel );
    this.tabs.set( id, { tab, panel, labelKey, render, count: options.count || null } );
    // keep the tabs in their fixed order (the arrow keys walk the Map, the eye the DOM)
    const rank = ( key ) => { const i = TAB_ORDER.indexOf( key ); return i < 0 ? TAB_ORDER.length : i; };
    const sorted = [ ...this.tabs ].sort( ( a, b ) => rank( a[ 0 ] ) - rank( b[ 0 ] ) );
    this.tabs = new Map( sorted );
    for ( const [ , entry ] of sorted ) this.tabList.append( entry.tab );
    if ( id === 'overview' ) panel.append( this.metadata );
    if ( this.context ) this.refresh();
  }

  showTab( id ) {
    if ( this.group || this.active === id || ! this.tabs.has( id ) ) return;
    this.active = id;
    this.refresh();
    this.body.scrollTop = 0;
    this.onLayout?.();
  }

  // the card of a group of parts or of a region; names: shown when the card has none (a region's)
  openGroup( id, manifest, state, names ) {
    const card = this.content?.cards.get( id );
    if ( card?.type !== 'group' && card?.type !== 'region' ) return false;
    this.group = id;
    this.groupNames = card.names || names || null;
    this.render( manifest, this.context?.part, state, this.context?.side );
    this.body.scrollTop = 0;
    return true;
  }

  closeGroup() {
    if ( ! this.group ) return false;
    this.group = null;
    return true;
  }

  refresh() {
    if ( this.context ) {
      const { manifest, part, state, side } = this.context;
      this.render( manifest, part, state, side );
    }
  }

  render( manifest, part, state, side = part?.side ) {
    const scroll = this.body.scrollTop;
    this.context = { manifest, part, state, side };
    document.getElementById( 'motion-row' )?.remove(); // (the last card's Play row stands outside the tabs: js/motion_ui.js)
    const group = this.group && this.content?.cards.get( this.group );
    renderCard( manifest, part, side );
    $( 'card-tip' ).hidden = true;
    this.tabList.hidden = ! part || !! group;
    this.actions.hidden = !! group;
    $( 'keep-hint' ).hidden = !! group;
    const close = $( 'card-close' );
    close.setAttribute( 'aria-label', t( group ? 'close' : 'deselect' ) );
    close.title = close.getAttribute( 'aria-label' );
    this.metadata.hidden = !! group;
    if ( ! part && ! group ) { try { this.onGroupView?.( null, null ); } catch ( e ) { /* nothing */ } return; }
    let card;
    if ( group ) {
      const other = getLang() === 'vi' ? 'en' : 'vi';
      const names = group.names || this.groupNames || { vi: '', en: '' };
      $( 'card-name' ).textContent = nameOf( names );
      // one language only: the line under the title holds the page language's other names ("còn gọi" / "also called")
      renderAka( $( 'card-alt' ), group.id, t( 'aka' ) );
      renderLatin( $( 'card-latin' ), group.id );
      this.card.hidden = false;
      // (a Vietnamese draft mark belongs to the Vietnamese name only; the English page's line under the title is its own names)
      if ( names.vi_draft && getLang() === 'vi' ) addDraft( $( 'card-name' ) );
      card = group;
    } else {
      card = this.content?.cardForPart( part.id, this.groups );
      if ( getLang() === 'vi' && this.content?.draftName( part.id, this.groups ) ) addDraft( $( 'card-name' ) );
    }
    const active = group ? 'overview' : this.active;
    this.tabList.setAttribute( 'aria-label', t( 'card_tabs' ) );
    for ( const [ id, { tab, panel, labelKey, render, count } ] of this.tabs ) {
      const shown = id === active;
      tab.textContent = t( labelKey );
      const n = count ? count( { card, manifest, part, state, content: this.content } ) : null;
      if ( n !== null && n !== undefined ) {
        const mark = element( 'span', 'tab-count', String( n ) );
        tab.append( ' ', mark );
      }
      tab.setAttribute( 'aria-selected', String( shown ) );
      tab.tabIndex = shown ? 0 : -1;
      panel.hidden = ! shown;
      if ( shown ) render( panel, { card, manifest, part, state, content: this.content } );
    }
    // the tooth numbering and occlusion cards show what they are about on the model (js/dental_marks.js);
    // any other card takes those marks away again
    try { this.onGroupView?.( group ? group.id : null, group ? this.tabs.get( 'overview' )?.panel : null ); } catch ( e ) { /* the card as it is */ }
    // 2026-12-17 (his ask): a group's card can hold more (its notes: js/notes_ui.js)
    if ( group && this.onGroupCard ) { try { this.onGroupCard( group.id, this.tabs.get( 'overview' )?.panel || this.body ); } catch ( e ) { /* the card as it is */ } }
    // a group of muscles: its action played on the model (js/motion_ui.js)
    if ( group && this.motionGroupRow ) { try { this.motionGroupRow( group.id, this.tabs.get( 'overview' )?.panel || this.body ); } catch ( e ) { /* the card as it is */ } }
    // a muscle's action, played on the model: above the card's buttons on every tab (js/motion_ui.js)
    if ( part && ! group && this.motionRow ) { try { this.motionRow( part, this.tabs.get( 'overview' )?.panel || this.body ); } catch ( e ) { /* the card as it is */ } }
    this.body.scrollTop = scroll;
  }

  changeSetting( key, value ) {
    this.onSetting( key, value );
    this.refresh();
    const target = $( 'card-crude' );
    target?.focus( { preventScroll: true } );
    this.onLayout?.();
  }

  renderOverview( panel, { card, part, state, content } ) {
    // Keep the shared fact-list node in the document so the stage 1 card renderer can find it.
    const previousIndex = panel.querySelector( '#bone-attachments' );
    const layout = element( 'div', 'section-overview' );
    const info = element( 'div', 'section-overview-info' );
    info.append( this.metadata );
    panel.textContent = '';
    panel.append( layout );
    if ( ! card || ! content ) { layout.append( info ); return; }

    // the Overview always shows all its text and facts (no Core | All switch here); only the core
    // landmarks are listed on it, the extra ones belong to the Landmarks tab, which has the switch
    const depth = 'all';
    // the memory tip first, under the name and its group (as on the skull card)
    const { tips } = content.tipLines( card, state.crude !== false, getLang() );
    const box = tipBox( {
      key: card.id, facts: content.facts, tips, all: content.tipLines( card, true, getLang() ).tips,
      crude: state.crude, crudeId: 'card-crude', sources: content.sources,
      onCrude: () => this.changeSetting( 'crude', state.crude === false ),
      onLayout: () => this.onLayout?.(),
    } );
    if ( box ) info.append( box );
    // a fact a shown sentence already says is not listed again as a bullet
    const said = new Set();
    for ( const row of content.sentences( card, depth ) ) {
      const text = element( 'p', 'section-description', nameOf( row ) );
      text.dataset.description = row.facts_in_text.join( ' ' );
      for ( const id of row.facts_in_text ) said.add( id );
      info.append( text );
    }
    // a part drawn bigger than real (so it can be seen) says so
    if ( card.scale_note ) info.append( element( 'p', 'section-scale-note', nameOf( card.scale_note ) ) );
    layout.append( info );

    const facts = content.factLines( card, depth ).filter( ( fact ) => ! said.has( fact.id ) );
    const more = element( 'div', 'section-overview-facts' );
    for ( const fact of facts.filter( ( f ) => f.kind === 'orientation' ) ) {
      more.append( element( 'h3', null, t( 'orientation_label' ) ), this.factLine( fact, 'p' ) );
    }
    const lines = facts.filter( ( f ) => f.kind !== 'orientation' );
    if ( lines.length ) {
      const list = element( 'ul', 'section-fact-lines' );
      for ( const fact of lines ) list.append( this.factLine( fact, 'li' ) );
      more.append( list );
    }
    if ( part && ! this.group ) {
      // with the Relations tab, the old attachment box is one line that opens the tab
      const summary = this.relationSummary?.( part, depth );
      if ( summary ) more.append( summary );
      else if ( ! this.relationSummary ) {
        const sites = content.boneAttachments( part.id, depth ).filter( ( site ) => site.card.depth !== 'all' );   // core landmarks only
        if ( sites.length ) more.append( this.attachmentIndex( part, depth, sites, previousIndex ) );
      }
    }
    if ( more.childNodes.length ) layout.append( more );
  }

  factLine( fact, type ) {
    const el = element( type, 'section-fact', nameOf( fact.text ) );
    el.dataset.factId = fact.id;
    el.dataset.factStatus = fact.status;
    if ( fact.kind === 'attachment' ) el.dataset.attachmentRelation = fact.relation;
    const badge = factBadge( fact.status );
    if ( badge ) el.append( ' ', badge );
    return el;
  }

  attachmentIndex( part, depth, sites, previous ) {
    const index = element( 'details', 'section-attachments' );
    index.id = 'bone-attachments';
    index.dataset.part = part.id;
    index.dataset.depth = depth;
    index.open = previous?.dataset.part === part.id && previous.dataset.depth === depth ? previous.open : depth === 'all';
    index.append( element( 'summary', null, t( 'muscle_attachments' ) ) );
    for ( const { card, facts } of sites ) {
      const site = element( 'section', 'section-attachment-site' );
      site.dataset.attachmentSite = card.id;
      const name = nameOf( card.names );
      const label = this.onAttachmentSite ? button( name, 'section-attachment-link' ) : element( 'h3', null, name );
      if ( this.onAttachmentSite ) {
        label.dataset.landmarkId = card.id;
        label.addEventListener( 'click', ( event ) => {
          if ( this.onAttachmentSite( card.id ) && event.detail === 0 ) {
            this.tabs.get( 'landmarks' )?.tab.focus( { preventScroll: true } );
          }
        } );
      }
      if ( getLang() === 'vi' && card.names.vi_draft ) addDraft( label );
      site.append( label );
      const list = element( 'ul', 'section-fact-lines' );
      for ( const fact of facts ) list.append( this.factLine( fact, 'li' ) );
      site.append( list );
      index.append( site );
    }
    index.addEventListener( 'toggle', () => { if ( index.isConnected ) this.onLayout?.(); } );
    return index;
  }
}
