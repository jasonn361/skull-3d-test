// The section card reuses the original card frame and part actions.
//
// (redesign, 2026-12-22) The card's text is a set of sections: the Overview, always shown, and under
// it (upright on a wide sheet: beside it) the sections the features add (Landmarks, Relations,
// Notes), ONE of them open at a time. `active` keeps the meaning it had when these were tabs:
// 'overview' while none of them is open, else the open one, so a feature that paints the model
// only while its own section is open (Relations) works as before. The row of chips above the text
// (#card-tabs, the old tabs) opens a section and brings it into view; a section's own heading
// opens and closes it.
import { getLang, nameCap, nameOf, t } from './i18n.js';
import { $, cardScroll, renderCard, scrollCard } from './ui.js';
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

// the sections' fixed order, whatever order their features arrive in
const TAB_ORDER = [ 'overview', 'landmarks', 'relations', 'questions' ];
// a section whose name is too long for its chip in the row of four: its own heading says the name in full
const HEADS = { landmarks: 'head_landmarks' };
// The words many sentences begin with ("Nguyên ủy: …", "Attachments: …"). In the table they are the row's label already.
const LEADS = {
  vi: [ 'Nguyên ủy', 'Bám tận', 'Động tác', 'Chức năng', 'Chỗ bám', 'Thần kinh', 'Mạch máu', 'Cấp máu' ],
  en: [ 'Origin', 'Insertion', 'Action', 'Function', 'Attachments', 'Nerve', 'Nerve supply', 'Blood supply' ],
};
// a sentence as [ its label, the rest ], the rest beginning with a capital; [ null, the sentence ] without one
function leadOf( text ) {
  const at = text.indexOf( ': ' ), label = at > 0 ? text.slice( 0, at ) : '';
  if ( ! LEADS[ getLang() ]?.includes( label ) ) return [ null, text ];
  const rest = text.slice( at + 2 );
  return [ label, rest.charAt( 0 ).toLocaleUpperCase( getLang() ) + rest.slice( 1 ) ];
}
// a section that waits for its feature: quiet bars where its lines will stand
function drawWait( panel ) {
  let box = panel.querySelector( '.sec-wait' );
  if ( ! box ) {
    box = element( 'div', 'sec-wait' );
    box.setAttribute( 'role', 'status' );
    for ( let i = 0; i < 4; i ++ ) box.append( element( 'i' ) );
    panel.append( box );
  }
  box.setAttribute( 'aria-label', t( 'sec_wait' ) );
}
// a muscle's overview: the kind of a sentence's fact (an attachment: its relation), and its label
const MUSCLE_ROWS = [ [ 'origin', 'fact_origin' ], [ 'insertion', 'fact_insertion' ], [ 'function', 'fact_action' ], [ 'innervation', 'fact_nerve' ], [ 'blood_supply', 'fact_blood' ] ];

export class SectionCard {
  constructor( { onSetting, onLayout, twoCol } ) {
    this.onSetting = onSetting;
    this.onLayout = onLayout;
    // upright on a wide sheet (main.js): the overview left, the other sections right, one of them always open
    this.twoCol = twoCol || ( () => false );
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
    this.main = element( 'div', 'card-main' ); // the overview
    this.side = element( 'div', 'card-side' ); // the other sections
    this.body.append( this.main, this.side );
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

  // The sections that features add some seconds after the page: their chips and headings stand there from the first
  // moment, so that nothing comes in under a finger later. One that is opened before its feature is there waits
  // (drawWait) and is filled in when it comes (addTab); one that does not come after all goes again (settle).
  expect( ids ) { for ( const id of ids ) this.addTab( id, 'tab_' + id, drawWait, { waits: true } ); }
  settle( id ) {
    const entry = this.tabs.get( id );
    if ( ! entry?.waits ) return;
    entry.tab.remove();
    entry.box.remove();
    this.tabs.delete( id );
    if ( this.active === id ) this.active = 'overview';
    this.refresh();
    this.onLayout?.();
  }

  // options.count( context ): a small number after the section's name (null: none)
  addTab( id, labelKey, render, options = {} ) {
    const had = this.tabs.get( id );
    if ( had ) {
      if ( ! had.waits || options.waits ) return;
      had.panel.textContent = '';
      Object.assign( had, { labelKey, render, count: options.count || null, waits: false } );
      if ( this.context ) this.refresh();
      return;
    }
    const overview = id === 'overview';
    const tab = button();
    const box = element( 'section', 'card-sec' );
    const panel = element( 'div', 'sec-panel' );
    box.dataset.sec = id;
    tab.id = 'card-tab-' + id;
    panel.id = 'card-panel-' + id;
    tab.setAttribute( 'role', 'tab' );
    tab.setAttribute( 'aria-controls', panel.id );
    tab.addEventListener( 'click', () => this.showTab( id ) );
    // the section's own heading: the overview's is plain (it is always open), another one opens and closes its section
    const head = overview ? element( 'h3', 'sec-head' ) : button( '', 'sec-head' );
    head.id = 'card-sec-' + id;
    const title = element( 'span', 'sec-t' ), mark = element( 'span', 'sec-n' );
    if ( ! overview ) {
      const chev = element( 'span', 'chev-i' );
      chev.setAttribute( 'aria-hidden', 'true' );
      head.append( chev );
      head.setAttribute( 'aria-controls', panel.id );
      head.setAttribute( 'aria-expanded', 'false' );
      head.addEventListener( 'click', () => this.toggleSection( id ) );
    }
    head.append( title, mark );
    panel.setAttribute( 'role', 'region' );
    panel.setAttribute( 'aria-labelledby', head.id );
    panel.hidden = true;
    box.append( head, panel );
    this.tabs.set( id, { tab, panel, box, head, title, mark, labelKey, render, count: options.count || null, waits: !! options.waits } );
    // keep the sections in their fixed order (the arrow keys walk the Map, the eye the DOM)
    const rank = ( key ) => { const i = TAB_ORDER.indexOf( key ); return i < 0 ? TAB_ORDER.length : i; };
    const sorted = [ ...this.tabs ].sort( ( a, b ) => rank( a[ 0 ] ) - rank( b[ 0 ] ) );
    this.tabs = new Map( sorted );
    for ( const [ key, entry ] of sorted ) {
      this.tabList.append( entry.tab );
      ( key === 'overview' ? this.main : this.side ).append( entry.box );
    }
    if ( this.context ) this.refresh();
  }

  // Opens a section (the overview: closes the others) and brings it into view.
  showTab( id ) {
    if ( this.group || ! this.tabs.has( id ) ) return;
    if ( this.active !== id ) {
      this.active = id;
      this.refresh();
      this.onLayout?.();
    }
    this.scrollToTab( id );
  }

  // a section's own heading: opens it, or closes it again (the overview alone is left; two
  // columns then show the first section, which is never closed there)
  toggleSection( id ) {
    if ( this.group ) return;
    if ( this.active !== id ) { this.showTab( id ); return; }
    this.endTail();
    this.active = 'overview';
    this.refresh();
    this.onLayout?.();
  }

  // the section open beside or under the overview now (null: none)
  openSection( group = this.group ) {
    if ( group || ! this.context?.part ) return null;
    if ( this.active !== 'overview' ) return this.active;
    return this.twoCol() ? [ ...this.tabs.keys() ].find( ( id ) => id !== 'overview' ) || null : null;
  }

  // what scrolls: the card's body (the side card), or upright the whole sheet
  scroller() {
    const o = getComputedStyle( this.body ).overflowY;
    return o === 'auto' || o === 'scroll' ? this.body : this.card;
  }

  // Brings a section's heading to the top of what scrolls, under the rows that stay there on the
  // sheet (the handle, the name, the chips). Side by side with the overview, a section whose heading is in
  // view opens there: the sheet moves only as far as the section needs to be seen. The overview: back to
  // the very top.
  scrollToTab( id ) {
    const entry = this.tabs.get( id );
    if ( ! entry || this.card.hidden || entry.box.hidden ) return;
    this.endTail();
    const scroller = this.scroller();
    if ( id === 'overview' ) { scroller.scrollTop = 0; return; }
    const stays = scroller === this.card
      ? [ $( 'sheet-handle' ), this.card.querySelector( '.card-head' ), this.tabList ].filter( ( el ) => el && getComputedStyle( el ).position === 'sticky' ) : [];
    const stay = () => stays.reduce( ( sum, el ) => sum + el.offsetHeight, 0 );
    const view = scroller.getBoundingClientRect(), head = entry.head.getBoundingClientRect();
    const inView = this.card.classList.contains( 'two-col' ) && head.top >= view.top + stay() - 1 && head.bottom <= view.bottom + 1;
    // (one pixel further: the rule above the section goes out of sight)
    const place = () => Math.max( 0, Math.round( entry.box.getBoundingClientRect().top - scroller.getBoundingClientRect().top + scroller.scrollTop - stay() ) + 1 );
    // One of the last sections ends before its heading can stand at the top: the room it lacks is left free under it.
    // What comes into the section later (the notes, read from the device) takes that room, and nothing moves.
    let tail = 0;
    const fill = () => {
      if ( this.card.hidden || entry.panel.hidden || this.scroller() !== scroller ) return this.endTail();
      for ( let i = 0; i < 2; i ++ ) { // (the second time: a card shorter than its window)
        const lacks = place() - ( scroller.scrollHeight - scroller.clientHeight );
        const next = Math.max( 0, tail + lacks );
        if ( Math.abs( next - tail ) < 1 ) return;
        this.side.style.setProperty( '--tail', ( tail = next ) + 'px' );
      }
    };
    // (the browser scrolls back while the section is emptied and filled again: until the student scrolls, the heading goes up again)
    let own = false;
    const moves = [ 'pointerdown', 'wheel', 'keydown' ], touched = () => { own = true; };
    const further = () => {
      const v = scroller.getBoundingClientRect(), box = entry.box.getBoundingClientRect(), by = Math.min( box.bottom - v.bottom, box.top - v.top - stay() );
      if ( by > 1 ) scroller.scrollTop += Math.round( by );
    };
    const up = inView ? () => { if ( ! own ) further(); } : () => { fill(); if ( ! own && this.tail ) scroller.scrollTop = place(); };
    for ( const name of moves ) scroller.addEventListener( name, touched, { capture: true, passive: true } );
    this.untouch = () => { for ( const name of moves ) scroller.removeEventListener( name, touched, { capture: true } ); };
    // (watched: the section, and the overview over it, which is shorter once the Relations are read)
    this.tail = new ResizeObserver( up );
    up();
    for ( const el of [ entry.panel, this.main ] ) this.tail?.observe( el );
  }
  endTail() {
    this.tail?.disconnect();
    this.untouch?.();
    this.tail = this.untouch = null;
    this.side.style.removeProperty( '--tail' );
  }

  // a new part's card starts at its top
  toTop() {
    this.endTail();
    scrollCard();
  }

  // the card of a group of parts or of a region; names: shown when the card has none (a region's)
  openGroup( id, manifest, state, names ) {
    const card = this.content?.cards.get( id );
    if ( card?.type !== 'group' && card?.type !== 'region' ) return false;
    this.group = id;
    this.groupNames = card.names || names || null;
    this.render( manifest, this.context?.part, state, this.context?.side );
    this.toTop();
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

  // top: the card begins at its top, which the caller sees to: where it stands now is neither read nor kept
  render( manifest, part, state, side = part?.side, { top = false } = {} ) {
    const scroll = top ? null : cardScroll();
    this.context = { manifest, part, state, side };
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
    this.card.classList.toggle( 'group-card', !! group );
    if ( ! part && ! group ) { try { this.onGroupView?.( null, null ); } catch ( e ) { /* nothing */ } return; }
    let card;
    if ( group ) {
      const other = getLang() === 'vi' ? 'en' : 'vi';
      const names = group.names || this.groupNames || { vi: '', en: '' };
      $( 'card-name' ).textContent = nameCap( names ); // (a title: the names are stored lower case)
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
    // the section open with the overview (see the head of this file)
    const open = this.openSection( group );
    this.card.classList.toggle( 'no-side', !! group || this.tabs.size < 2 );
    this.tabList.setAttribute( 'aria-label', t( 'card_tabs' ) );
    const context = { card, manifest, part, state, content: this.content };
    for ( const [ id, { tab, panel, box, head, title, mark, labelKey, render, count } ] of this.tabs ) {
      const overview = id === 'overview', shown = overview || id === open;
      const label = t( labelKey ), full = HEADS[ id ] ? t( HEADS[ id ] ) : label;
      tab.textContent = label;
      if ( title.textContent !== full ) title.textContent = full;
      const n = count ? count( context ) : null;
      const has = n !== null && n !== undefined;
      if ( has ) tab.append( ' ', element( 'span', 'tab-count', String( n ) ) );
      const text = has ? String( n ) : '';
      if ( mark.textContent !== text ) mark.textContent = text;
      tab.setAttribute( 'aria-selected', String( id === active ) );
      tab.tabIndex = id === active ? 0 : -1;
      box.hidden = !! group && ! overview;
      if ( ! overview ) head.setAttribute( 'aria-expanded', String( shown ) );
      panel.hidden = ! shown;
      if ( shown ) render( panel, context );
    }
    // the tooth numbering and occlusion cards show what they are about on the model (js/dental_marks.js);
    // any other card takes those marks away again
    try { this.onGroupView?.( group ? group.id : null, group ? this.tabs.get( 'overview' )?.panel : null ); } catch ( e ) { /* the card as it is */ }
    // 2026-12-17 (his ask): a group's card can hold more (its notes: js/notes_ui.js)
    if ( group && this.onGroupCard ) { try { this.onGroupCard( group.id, this.tabs.get( 'overview' )?.panel || this.body ); } catch ( e ) { /* the card as it is */ } }
    // a group of muscles: its action played on the model (js/motion_ui.js)
    if ( group && this.motionGroupRow ) { try { this.motionGroupRow( group.id, this.tabs.get( 'overview' )?.panel || this.body ); } catch ( e ) { /* the card as it is */ } }
    if ( scroll?.some( Boolean ) ) scrollCard( scroll ); // (one that stood at its top still does)
  }

  changeSetting( key, value ) {
    this.onSetting( key, value );
    this.refresh();
    const target = $( 'card-crude' );
    target?.focus( { preventScroll: true } );
    this.onLayout?.();
  }

  renderOverview( panel, { card, part, state, content } ) {
    // (the group and the side, #card-facts, stay under the name: ui.js renderCard fills them there)
    const previousIndex = panel.querySelector( '#bone-attachments' );
    const layout = element( 'div', 'section-overview' );
    const info = element( 'div', 'section-overview-info' );
    panel.textContent = '';
    panel.append( layout );
    if ( ! card || ! content ) { layout.append( info ); return; }

    // the Overview always shows all its text and facts (no Core | All switch here); only the core
    // landmarks are listed on it, the extra ones belong to the Landmarks tab, which has the switch
    const depth = 'all';
    // a muscle's action, played on the model (js/motion_ui.js): a control, so it stands right under the card's buttons
    if ( part && ! this.group ) this.motionRow?.( part, info );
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
    const rows = content.sentences( card, depth );
    for ( const row of rows ) for ( const id of row.facts_in_text ) said.add( id );
    this.overviewText( info, card, rows, content );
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

  // The overview's sentences, made easy to scan (the person, 2026-12-17: the card "reads like a
  // Word-doc paragraph"). A muscle's sentences stand under the label of what each one says: origin,
  // insertion, action, nerve, blood supply (the kind of the sentence's one fact; a sentence of
  // another kind stays a plain line above the table). The sentences of any other card that begin with a
  // label of their own (a ligament's attachments and function) make such a table too. All the others are
  // a list, the clinical ones under their own heading. No sentence is rewritten, none is left out; only a
  // label at its beginning is not said twice.
  overviewText( info, card, rows, content ) {
    const kindOf = ( row ) => {
      const kinds = new Set( row.facts_in_text.map( ( id ) => {
        const fact = content.facts.get( id );
        return fact ? ( fact.kind === 'attachment' ? fact.relation : fact.kind ) : null;
      } ) );
      return kinds.size === 1 ? [ ...kinds ][ 0 ] : null;
    };
    const line = ( row, type, text = nameOf( row ) ) => {
      const el = element( type, 'section-description', text );
      el.dataset.description = row.facts_in_text.join( ' ' );
      return el;
    };
    const table = ( groups ) => {
      const dl = element( 'dl', 'fact-table' );
      for ( const [ kind, label, items ] of groups ) {
        const pair = element( 'div', 'fact-row' ), value = element( 'dd' );
        pair.dataset.kind = kind;
        for ( const row of items ) value.append( line( row, 'p', leadOf( nameOf( row ) )[ 1 ] ) );
        pair.append( element( 'dt', null, label ), value );
        dl.append( pair );
      }
      return dl;
    };
    if ( card.type === 'muscle' ) {
      const by = new Map();
      for ( const row of rows ) {
        const kind = kindOf( row );
        if ( MUSCLE_ROWS.some( ( [ id ] ) => id === kind ) ) by.set( kind, [ ...( by.get( kind ) || [] ), row ] );
        else info.append( line( row, 'p' ) );
      }
      if ( by.size ) info.append( table( MUSCLE_ROWS.filter( ( [ kind ] ) => by.has( kind ) ).map( ( [ kind, key ] ) => [ kind, t( key ), by.get( kind ) ] ) ) );
      return;
    }
    const clinical = rows.filter( ( row ) => kindOf( row ) === 'clinical' );
    const plain = rows.filter( ( row ) => ! clinical.includes( row ) );
    const list = ( items ) => { const ul = element( 'ul', 'section-lines' ); for ( const row of items ) ul.append( line( row, 'li' ) ); return ul; };
    const labelled = plain.map( ( row ) => [ kindOf( row ), leadOf( nameOf( row ) )[ 0 ], [ row ] ] ).filter( ( [ , label ] ) => label );
    const others = plain.filter( ( row ) => ! leadOf( nameOf( row ) )[ 0 ] );
    if ( labelled.length ) info.append( table( labelled ) );
    if ( others.length ) info.append( list( others ) );
    if ( clinical.length ) info.append( element( 'h4', 'section-lines-k', t( 'rel_group_clinical' ) ), list( clinical ) );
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
