// Text lookup: manifest.ui_text first, then the few extra strings this page needs.
const EXTRA = {
  triangles: { en: 'triangles', vi: 'tam giác' },
  group: { en: 'Group', vi: 'Nhóm' },
  side: { en: 'Side', vi: 'Bên' },
  side_left: { en: 'Left side', vi: 'Bên trái' },
  side_right: { en: 'Right side', vi: 'Bên phải' },
  side_mid: { en: 'Midline', vi: 'Đường giữa' },
  colouring: { en: 'Colouring', vi: 'Tô màu' },
  language: { en: 'Language', vi: 'Ngôn ngữ' },
  close: { en: 'Close', vi: 'Đóng' },
  deselect: { en: 'Deselect', vi: 'Bỏ chọn' }, // the card's X: it ends the selection
  hidden: { en: 'Hidden', vi: 'Đang ẩn' },
  run_all: { en: 'Run all', vi: 'Chạy tất cả' },
  stress: { en: 'Stress', vi: 'Thử tải' },
  context_lost: { en: '3D view paused. Restoring…', vi: 'Hình 3D tạm dừng. Đang khôi phục…' },
  context_restored: { en: '3D view is back.', vi: 'Hình 3D đã trở lại.' },
  context_failed: { en: 'The 3D view did not come back.', vi: 'Hình 3D không khôi phục được.' },
  reload: { en: 'Reload', vi: 'Tải lại' },
  model_label: { en: '3D skull. Drag to turn it; on the keyboard, arrow keys turn it and + or - zoom.', vi: 'Hộp sọ 3D. Kéo để xoay; trên bàn phím, phím mũi tên để xoay, + hoặc - để phóng to, thu nhỏ.' },
  load_error: { en: 'Could not load the model.', vi: 'Không tải được mô hình.' },
  retry: { en: 'Try again', vi: 'Thử lại' },
  fallback_note: { en: 'Simple shading (fallback)', vi: 'Tô bóng đơn giản (dự phòng)' },
  // the line under the name card's buttons ({isolate} and {parts} are the real button labels)
  keep_hint: { en: 'To see several parts together: tap “{isolate}”, then add more from the “{parts}” list.', vi: 'Xem nhiều phần cùng lúc: bấm “{isolate}”, rồi chọn thêm trong “{parts}”.' },
  keep_count: { en: 'Showing {n} of {total} parts. Add more from the “{parts}” list.', vi: 'Đang hiện {n}/{total} phần. Chọn thêm trong “{parts}”.' },
  // stage 1 (from the strings file of the build plan; {name} slots are filled by the page)
  display: { en: 'Display', vi: 'Hiển thị' },
  display_menu: { en: 'Display options', vi: 'Tùy chọn hiển thị' },
  credits: { en: 'Credits', vi: 'Nguồn' },
  reload: { en: 'Reload page', vi: 'Tải lại trang' },
  reset_full: { en: 'Reset: show everything, home view', vi: 'Đặt lại: hiện tất cả, về góc nhìn ban đầu' },
  parts_open: { en: 'Open the parts list', vi: 'Mở danh sách các phần' },
  parts_close: { en: 'Close the parts list', vi: 'Đóng danh sách các phần' },
  search_label: { en: 'Find a part', vi: 'Tìm một phần' },
  search_placeholder: { en: 'Search a name or tooth number', vi: 'Tìm tên hoặc số răng' },
  search_clear: { en: 'Clear the search', vi: 'Xóa ô tìm kiếm' },
  nothing_found: { en: 'Nothing found', vi: 'Không tìm thấy' },
  eye_hide: { en: 'Hide {name}', vi: 'Ẩn {name}' },
  eye_show: { en: 'Show {name}', vi: 'Hiện {name}' },
  group_open: { en: 'Open the group {name}', vi: 'Mở nhóm {name}' },
  group_close: { en: 'Close the group {name}', vi: 'Thu gọn nhóm {name}' },
  card_fold: { en: 'Fold the card', vi: 'Thu gọn thẻ' },
  card_unfold: { en: 'Show the whole card', vi: 'Xem cả thẻ' },
  sheet_handle: { en: 'Change the card\'s height', vi: 'Đổi chiều cao của thẻ' },
  apart: { en: 'Spread apart', vi: 'Tách ra' },
  together: { en: 'Put back', vi: 'Ghép lại' },
  // the floating "Put back" (shown while parts are off their home and the card shows no "Put back")
  together_all: { en: 'Put back: every part to its place', vi: 'Ghép lại: mọi phần về chỗ cũ' },
  // "Spread apart": the arrow that slides the selected part along its way out, and the button
  // that puts it back
  rail_out: { en: 'Slide out', vi: 'Kéo ra' },
  rail_home: { en: 'Back in place', vi: 'Về chỗ cũ' },
  // the notice while the model file is still on its way 45 s after the 3D code started (shown in
  // both languages, Vietnamese first)
  slow_model: { en: 'The model is still loading; the connection may be slow.', vi: 'Mô hình vẫn đang tải; có thể kết nối mạng đang chậm.' },
};

let lang = 'vi';
let table = {};

export function initText( uiText ) { table = { ...EXTRA, ...uiText }; }
export function setLang( l ) { lang = l === 'en' ? 'en' : 'vi'; document.documentElement.lang = lang; }
export function getLang() { return lang; }
export function t( key ) {
  const e = table[ key ];
  if ( ! e ) return key;
  return e[ lang ] ?? e.en ?? key;
}
// The text of a key in one language as the table holds it, with no fall-back to the other
// language ('' when it has none)
export function textIn( key, l ) {
  const s = table[ key ]?.[ l ];
  return typeof s === 'string' ? s : '';
}
// Name of a manifest entry ({en, vi}) in the current language.
export function nameOf( entry ) { return entry ? ( entry[ lang ] || entry.en ) : ''; }
// A text with {name} slots filled from `values` (unknown slots stay as they are).
export function fill( text, values ) { return text.replace( /\{(\w+)\}/g, ( m, k ) => ( k in values ? String( values[ k ] ) : m ) ); }

// Fill every [data-t] element; [data-t-aria] sets aria-label / title.
export function applyText( root = document ) {
  root.querySelectorAll( '[data-t]' ).forEach( ( el ) => { el.textContent = t( el.dataset.t ); } );
  root.querySelectorAll( '[data-t-aria]' ).forEach( ( el ) => {
    const s = t( el.dataset.tAria );
    el.setAttribute( 'aria-label', s );
    if ( el.tagName !== 'CANVAS' ) el.title = s;
  } );
  root.querySelectorAll( '[data-t-ph]' ).forEach( ( el ) => { el.placeholder = t( el.dataset.tPh ); } );
}
