// The section card reuses the original card frame and part actions.
import { getLang, nameOf, t } from './i18n.js';
import { $, renderCard } from './ui.js';

const ORIGIN = {
  'circulating-vi': 'origin_vi_students',
  'circulating-en': 'origin_international',
  'textbook-simile': 'origin_textbook',
  'name-meaning': 'origin_name',
  'our-own': 'origin_app',
};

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

function addDraft( el ) {
  const badge = element( 'span', 'section-card-badge', t( 'tag_draft' ) );
  el.append( ' ', badge );
}

export class SectionCard {
  constructor( { onSetting, onLayout } ) {
    this.onSetting = onSetting;
    this.onLayout = onLayout;
    this.onAttachmentSite = null;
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

  addTab( id, labelKey, render ) {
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
    this.tabs.set( id, { tab, panel, labelKey, render } );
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

  openGroup( id, manifest, state ) {
    const card = this.content?.cards.get( id );
    if ( card?.type !== 'group' ) return false;
    this.group = id;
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
    const group = this.group && this.content?.cards.get( this.group );
    renderCard( manifest, part, false, side );
    $( 'card-tip' ).hidden = true;
    this.tabList.hidden = ! part || !! group;
    this.actions.hidden = !! group;
    $( 'keep-hint' ).hidden = !! group;
    const close = $( 'card-close' );
    close.setAttribute( 'aria-label', t( group ? 'close' : 'deselect' ) );
    close.title = close.getAttribute( 'aria-label' );
    this.metadata.hidden = !! group;
    if ( ! part && ! group ) return;
    let card;
    if ( group ) {
      const other = getLang() === 'vi' ? 'en' : 'vi';
      $( 'card-name' ).textContent = nameOf( group.names );
      $( 'card-alt' ).textContent = group.names[ other ] || '';
      $( 'card-alt' ).lang = other;
      this.card.hidden = false;
      if ( group.names.vi_draft ) addDraft( getLang() === 'vi' ? $( 'card-name' ) : $( 'card-alt' ) );
      card = group;
    } else {
      card = this.content?.cardForPart( part.id, this.groups );
      if ( this.content?.draftName( part.id, this.groups ) ) addDraft( getLang() === 'vi' ? $( 'card-name' ) : $( 'card-alt' ) );
    }
    const active = group ? 'overview' : this.active;
    this.tabList.setAttribute( 'aria-label', t( 'card_tabs' ) );
    for ( const [ id, { tab, panel, labelKey, render } ] of this.tabs ) {
      const shown = id === active;
      tab.textContent = t( labelKey );
      tab.setAttribute( 'aria-selected', String( shown ) );
      tab.tabIndex = shown ? 0 : -1;
      panel.hidden = ! shown;
      if ( shown ) render( panel, { card, manifest, part, state, content: this.content } );
    }
    this.body.scrollTop = scroll;
  }

  changeSetting( key, value ) {
    this.onSetting( key, value );
    this.refresh();
    const target = key === 'depth' ? this.body.querySelector( `[data-depth="${ value }"]` ) : $( 'card-crude' );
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

    const depth = state.depth === 'all' ? 'all' : 'core';
    const switcher = element( 'div', 'seg' );
    switcher.id = 'card-depth';
    switcher.setAttribute( 'role', 'group' );
    switcher.setAttribute( 'aria-label', t( 'depth_label' ) );
    for ( const value of [ 'core', 'all' ] ) {
      const control = button( t( 'depth_' + value ) );
      control.dataset.depth = value;
      control.setAttribute( 'aria-pressed', String( depth === value ) );
      control.addEventListener( 'click', () => { if ( depth !== value ) this.changeSetting( 'depth', value ); } );
      switcher.append( control );
    }
    info.prepend( switcher );
    for ( const row of content.sentences( card, depth ) ) {
      const text = element( 'p', 'section-description', nameOf( row ) );
      text.dataset.description = row.facts_in_text.join( ' ' );
      info.append( text );
    }

    const facts = content.factLines( card, depth );
    for ( const fact of facts.filter( ( f ) => f.kind === 'orientation' ) ) {
      info.append( element( 'h3', null, t( 'orientation_label' ) ), this.factLine( fact, 'p' ) );
    }
    const lines = facts.filter( ( f ) => f.kind !== 'orientation' );
    if ( lines.length ) {
      const list = element( 'ul', 'section-fact-lines' );
      for ( const fact of lines ) list.append( this.factLine( fact, 'li' ) );
      info.append( list );
    }
    if ( part && ! this.group ) {
      const sites = content.boneAttachments( part.id, depth );
      if ( sites.length ) info.append( this.attachmentIndex( part, depth, sites, previousIndex ) );
    }
    layout.append( info );
    const { noRule, tips } = content.tipLines( card, state.crude !== false, getLang() );
    if ( noRule || tips.length || content.tips[ card.id ] ) layout.append( this.tipList( state, noRule, tips ) );
  }

  factLine( fact, type ) {
    const el = element( type, 'section-fact', nameOf( fact.text ) );
    el.dataset.factId = fact.id;
    el.dataset.factStatus = fact.status;
    if ( fact.kind === 'attachment' ) el.dataset.attachmentRelation = fact.relation;
    el.append( ' ', element( 'span', 'section-card-badge', t( 'badge_' + fact.status ) ) );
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

  tipList( state, noRule, tips ) {
    const lang = getLang();
    const list = element( 'div', 'section-tips' );
    list.append( element( 'h3', null, t( 'tip' ) ) );
    const crude = button( t( 'crude_switch' ), 'section-crude-toggle' );
    crude.id = 'card-crude';
    crude.setAttribute( 'aria-pressed', String( state.crude !== false ) );
    crude.addEventListener( 'click', () => this.changeSetting( 'crude', state.crude === false ) );
    list.append( crude );
    if ( noRule ) list.append( element( 'p', 'section-tip-rule', t( 'no_rule_line' ) ) );
    const entries = new Map();
    for ( const tip of tips ) {
      const entry = element( 'article', 'tip section-tip' );
      entry.tabIndex = -1;
      entry.lang = lang;
      entry.dataset.tipId = tip.id;
      entry.dataset.tipRating = tip.rating;
      entry.append( element( 'p', 'section-tip-main', tip.text[ lang ] ) );
      if ( tip.rating !== 'clean' ) entry.append( element( 'span', 'section-card-badge', t( 'tag_' + tip.rating ) ) );
      if ( ! tip.checked.vi_reader ) entry.append( element( 'span', 'section-card-badge', t( 'tag_draft' ) ) );
      for ( const row of [ tip.why, tip.caveat ] ) if ( row?.[ lang ] ) entry.append( element( 'p', 'section-tip-detail', row[ lang ] ) );
      const origin = ORIGIN[ tip.origin?.type ];
      if ( origin ) entry.append( element( 'p', 'muted section-tip-origin', t( origin ) ) );
      if ( tip.twin ) {
        const twin = button( t( 'clean_twin' ), 'section-tip-twin' );
        twin.addEventListener( 'click', () => {
          const clean = entries.get( tip.twin );
          clean?.scrollIntoView( { block: 'nearest' } );
          clean?.focus( { preventScroll: true } );
        } );
        entry.append( twin );
      }
      entries.set( tip.id, entry );
      list.append( entry );
    }
    return list;
  }
}
