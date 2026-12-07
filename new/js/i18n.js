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
  picture_view: { en: 'Picture view', vi: 'Xem bằng hình ảnh' },
  credits: { en: 'Credits', vi: 'Nguồn' },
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
  card_unfold: { en: 'Unfold the card', vi: 'Mở thẻ' },
  sheet_handle: { en: 'Change the card\'s height', vi: 'Đổi chiều cao của thẻ' },
  apart: { en: 'Spread apart', vi: 'Tách ra' },
  together: { en: 'Put back', vi: 'Ghép lại' },
  slow_net: { en: 'Slow connection? Use the pictures meanwhile.', vi: 'Mạng chậm? Xem tạm bằng hình ảnh trong lúc chờ.' },
  slow_device: { en: 'Is the 3D model slow on this device? Try the picture view.', vi: 'Mô hình 3D chạy chậm trên máy này? Thử xem bằng hình ảnh.' },
  pictures_note_load: { en: 'The 3D model did not load this time, so the page shows still pictures. Tap a part of the picture to see its name and memory tip.', vi: 'Mô hình 3D chưa tải được lần này, nên trang đang hiện hình tĩnh. Chạm vào một phần trên hình để xem tên và mẹo nhớ.' },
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
