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
  search_placeholder: { en: 'Search a name or number', vi: 'Tìm tên hoặc số' },
  card_link: { en: 'Card: {name}', vi: 'Thẻ: {name}' },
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

// Section UI translations copied from the supplied strings.
const SECTION_TEXT = {
  muscle_attachments: {"vi": "Chỗ bám của cơ", "en": "Muscle attachments"},
  section_skull: {"vi": "Xương đầu mặt", "en": "Skull"},
  section_lower_limb: {"vi": "Chi dưới", "en": "Lower limb"},
  section_choose: {"vi": "Chọn chương", "en": "Choose a chapter"},
  section_moved: {"vi": "Đang mở chương Chi dưới. Muốn học Xương đầu mặt, chạm vào nút “Chi dưới” ở góc trên bên trái.", "en": "The lower limb is open. To study the skull, tap the “Lower limb” button at the top left."},
  review_due: {"vi": "Ôn tập: có mục cần ôn hôm nay", "en": "Review: items are due today"},
  depth_label: {"vi": "Nội dung thẻ", "en": "Card content"},
  pictures_no_review: {"vi": "Câu hỏi và phần ôn tập hằng ngày chỉ có trong mô hình 3D.", "en": "Questions and the daily review are only in the 3D model."},
  home_region: {"vi": "Vùng chính: {region}", "en": "Main region: {region}"},
  tab_overview: {"vi": "Tổng quan", "en": "Overview"},
  tab_landmarks: {"vi": "Mốc", "en": "Landmarks"},
  tab_questions: {"vi": "Câu hỏi", "en": "Questions"},
  card_tabs: {"vi": "Các mục của thẻ", "en": "Card sections"},
  landmarks_open: {"vi": "Mở danh sách mốc của {name}", "en": "Open the landmark list of {name}"},
  landmarks_close: {"vi": "Thu gọn danh sách mốc của {name}", "en": "Close the landmark list of {name}"},
  back_to_landmarks: {"vi": "‹ Mốc", "en": "‹ Landmarks"},
  landmark_plain: {"vi": "{name}: một mốc của {bone}, ở vùng {region}.", "en": "{name}: a landmark of the {bone}, in the {region} region."},
  landmark_plain_bone: {"vi": "{name}: một mốc của {bone}.", "en": "{name}: a landmark of the {bone}."},
  kind_point: {"vi": "Điểm", "en": "Point"},
  kind_area: {"vi": "Vùng", "en": "Area"},
  kind_line: {"vi": "Gờ / đường", "en": "Ridge / line"},
  show_on_model: {"vi": "Xem trên mô hình", "en": "Show on model"},
  questions_on_this: {"vi": "Câu hỏi về mốc này", "en": "Questions on this landmark"},
  landmark_alone: {"vi": "Xương bên cạnh che mốc này, nên đang hiện riêng {name}.", "en": "A neighbouring bone covers this landmark, so {name} is shown alone."},
  show_landmarks: {"vi": "Hiện mốc", "en": "Show landmarks"},
  landmark_none: {"vi": "Xương này chưa có mốc nào được đặt tên.", "en": "This bone has no named landmarks yet."},
  landmark_none_core: {"vi": "Xương này không có mốc cốt lõi; chọn Tất cả để xem các mốc mở rộng.", "en": "This bone has no core landmarks; choose All to see the extra ones."},
  landmark_no_extra: {"vi": "Xương này không có mốc mở rộng: Tất cả cũng chính là Cốt lõi.", "en": "This bone has no extra landmarks: All shows the same as Core."},
  mirror: {"vi": "Đối xứng", "en": "Mirror"},
  mirror_faint: {"vi": "Mờ", "en": "Faint"},
  mirror_off: {"vi": "Tắt", "en": "Off"},
  depth_core: {"vi": "Cốt lõi", "en": "Core"},
  depth_all: {"vi": "Tất cả", "en": "All"},
  mode_names: {"vi": "Chỉ tên", "en": "Names only"},
  mode_detail: {"vi": "Tên + chi tiết", "en": "Names + detail"},
  crude_switch: {"vi": "Hiện mẹo bựa", "en": "Show crude tips"},
  tag_cheeky: {"vi": "Hơi bựa", "en": "Cheeky"},
  tag_crude: {"vi": "Mẹo bựa", "en": "Crude"},
  tag_draft: {"vi": "Bản nháp", "en": "Draft"},
  no_rule_line: {"vi": "Chưa có câu vè quen thuộc cho phần này; dưới đây là mẹo của ứng dụng.", "en": "No well-known rhyme exists for this part; below are the app's own tips."},
  origin_vi_students: {"vi": "Mẹo nhớ sinh viên Việt hay dùng", "en": "Common among Vietnamese students"},
  origin_international: {"vi": "Mẹo nhớ quốc tế", "en": "International mnemonic"},
  origin_textbook: {"vi": "Ví von trong giáo trình", "en": "Textbook comparison"},
  origin_name: {"vi": "Nghĩa của tên", "en": "What the name means"},
  origin_app: {"vi": "Mẹo của ứng dụng", "en": "The app's own tip"},
  origin_adapted: {"vi": "Phỏng theo mẹo nhớ quốc tế", "en": "Adapted from an international mnemonic"},
  badge_draft: {"vi": "Nháp", "en": "Draft"},
  badge_sourced: {"vi": "Có nguồn", "en": "Sourced"},
  badge_cross_checked: {"vi": "Đã đối chiếu", "en": "Cross-checked"},
  badge_disputed: {"vi": "Nguồn khác nhau", "en": "Sources differ"},
  review_button: {"vi": "Ôn tập", "en": "Review"},
  review_today: {"vi": "Hôm nay: {due} mục cần ôn, {new} mục mới", "en": "Today: {due} to review, {new} new"},
  review_start: {"vi": "Bắt đầu", "en": "Start"},
  review_new_from: {"vi": "Học mới từ vùng:", "en": "New items from:"},
  review_only_today: {"vi": "Hôm nay chỉ ôn, chưa học mới", "en": "Today: review only, no new items"},
  review_next: {"vi": "Tiếp", "en": "Next"},
  review_open_card: {"vi": "Xem thẻ", "en": "Open card"},
  review_done: {"vi": "Xong phần ôn hôm nay. Lần ôn tới: {date}", "en": "Today's review is done. Next review: {date}"},
  add_to_review: {"vi": "Thêm vào ôn tập hôm nay", "en": "Add to today's review"},
  q_name_it: {"vi": "Đây là mốc nào?", "en": "Which landmark is this?"},
  q_name_it_bone: {"vi": "Đây là xương nào?", "en": "Which bone is this?"},
  q_name_it_group: {"vi": "Đây là những xương nào?", "en": "Which bones are these?"},
  q_right: {"vi": "Đúng", "en": "Correct"},
  q_wrong: {"vi": "Chưa đúng", "en": "Not quite"},
  q_point_it: {"vi": "Chạm vào: {name}", "en": "Tap: {name}"},
  q_type_name: {"vi": "Gõ tên", "en": "Type the name"},
  q_show_answer: {"vi": "Hiện đáp án", "en": "Show answer"},
  q_remembered: {"vi": "Đã nhớ", "en": "Remembered"},
  q_not_yet: {"vi": "Chưa nhớ", "en": "Not yet"},
  q_why_not: {"vi": "Vì sao không phải:", "en": "Why not:"},
  q_station: {"vi": "Trạm thực hành: {region}", "en": "Practice station: {region}"},
  station_row: {"vi": "Trạm thực hành", "en": "Practice stations"},
  q_timer: {"vi": "Bấm giờ", "en": "Timer"},
  q_touched: {"vi": "Vừa chạm vào: {name}", "en": "You touched: {name}"},
  q_orientation: {"vi": "Định hướng xương này thế nào? Đây là xương bên nào?", "en": "How do you hold this bone the right way up, and which side is it?"},
  orientation_label: {"vi": "Định hướng", "en": "How to hold it"},
  back_to_review: {"vi": "‹ Ôn tập", "en": "‹ Review"},
  clean_twin: {"vi": "Xem bản sạch", "en": "Clean version"},
  clean_twin_hide: {"vi": "Ẩn bản sạch", "en": "Hide the clean version"},
  tip_more: {"vi": "Xem thêm", "en": "More"},
  tip_less: {"vi": "Thu gọn", "en": "Less"},
  tips_more: {"vi": "Thêm mẹo ({n})", "en": "More tips ({n})"},
  tips_more_plain: {"vi": "Thêm mẹo", "en": "More tips"},
  tips_fewer: {"vi": "Ẩn bớt mẹo", "en": "Fewer tips"},
  tips_app_note: {"vi": "Mẹo không ghi nguồn gốc là mẹo của ứng dụng.", "en": "Tips with no origin given are the app's own."},
  tip_source: {"vi": "Nguồn", "en": "Source"},
  books_differ: {"vi": "sách khác nhau", "en": "books differ"},
  save_file: {"vi": "Lưu tiến độ ra tệp", "en": "Save progress to a file"},
  load_file: {"vi": "Mở tệp tiến độ", "en": "Load a progress file"},
  load_done: {"vi": "Đã gộp {n} lượt học từ tệp.", "en": "Study records merged from the file: {n}."},
  load_none: {"vi": "Tệp này không có gì mới; tiến độ vẫn như cũ.", "en": "This file holds nothing new; the progress is unchanged."},
  load_bad: {"vi": "Không đọc được tệp này dưới dạng tệp tiến độ của ứng dụng; không có gì thay đổi.", "en": "This file could not be read as a progress file of this app; nothing was changed."},
  storage_none: {"vi": "Tiến độ vừa học chưa lưu được trên thiết bị này. Ứng dụng vẫn đang tự thử lưu lại. Nếu đóng trang trước khi lưu được, tiến độ này sẽ bị mất.", "en": "Recent progress is not saved on this device yet. The app keeps trying by itself. If the page is closed before it is saved, this progress will be lost."},
  hint_home_screen: {"vi": "Thêm vào Màn hình chính để mở nhanh và giữ tiến độ học lâu hơn. Chia sẻ > Thêm vào MH chính > mở từ biểu tượng.", "en": "Add to Home Screen to open faster and keep your progress longer. Share > Add to Home Screen > open from the icon."},
  hint_install_laptop: {"vi": "Có thể cài ứng dụng để mở nhanh hơn: xem “Hướng dẫn cài đặt”.", "en": "The app can be installed to open faster: see “How to install”."},
  hint_ok: {"vi": "Đã hiểu", "en": "Got it"},
  install_guide_link: {"vi": "Hướng dẫn cài đặt", "en": "How to install"},
  guide_title: {"vi": "Cách cài ứng dụng Giải phẫu 3D", "en": "How to install Giải phẫu 3D"},
  guide_ipad_head: {"vi": "Trên iPad", "en": "On the iPad"},
  guide_ipad_steps: {"vi": "Trong Safari, mở trang mô hình 3D (liên kết “← Quay lại mô hình” ở cuối trang này). Chạm Chia sẻ > Thêm vào MH chính (Add to Home Screen) > Thêm. Trên iPadOS 26 trở lên, mục này có tên Thêm vào Màn hình chính; nếu chưa thấy, chạm nút xem thêm trong bảng Chia sẻ trước. Từ đó luôn mở bằng biểu tượng mới trên Màn hình chính.", "en": "In Safari, open the page with the 3D model (the “← Back to the model” link at the foot of this page). Tap Share > Add to Home Screen > Add. On iPadOS 26 and later, if Add to Home Screen is not shown, first tap the button for more options in the Share sheet. From then on, always open it from the new icon on the Home Screen."},
  guide_laptop_head: {"vi": "Trên máy tính xách tay", "en": "On the laptop"},
  guide_laptop_steps: {"vi": "Trong Edge hoặc Chrome, mở trang mô hình 3D (liên kết “← Quay lại mô hình” ở cuối trang này). Bấm nút ba chấm ở góc trên bên phải của trình duyệt. Trong Edge: Ứng dụng (Apps) > Cài đặt site này dưới dạng ứng dụng (Install this site as an app); mục Ứng dụng có thể nằm trong Các công cụ khác (More tools). Trong Chrome: Truyền, lưu và chia sẻ (Cast, save, and share) > Cài đặt trang dưới dạng ứng dụng... (Install page as app...). Rồi xác nhận. Từ đó mở bằng biểu tượng của ứng dụng.", "en": "In Edge or Chrome, open the page with the 3D model (the “← Back to the model” link at the foot of this page). Click the three dots at the top right of the browser. In Edge: Apps > Install this site as an app; Apps may be inside More tools. In Chrome: Cast, save, and share > Install page as app... Then confirm. From then on, open it from the app's icon."},
  guide_move_head: {"vi": "Chuyển tiến độ từ tab Safari sang biểu tượng (chỉ khi cần)", "en": "Moving progress from a Safari tab to the icon (only if needed)"},
  guide_move_steps: {"vi": "Trên iPad, tab Safari và biểu tượng giữ tiến độ riêng. Nếu đã học trong tab Safari: trong tab đó, chạm Hiển thị > Lưu tiến độ ra tệp và lưu vào ứng dụng Tệp. Rồi mở ứng dụng từ biểu tượng, chạm Hiển thị > Mở tệp tiến độ và chọn tệp vừa lưu. Tiến độ được gộp lại, không mất gì.", "en": "On the iPad, a Safari tab and the icon keep separate progress. If there is progress in a Safari tab: in that tab, tap Display > Save progress to a file and save it in the Files app. Then open the app from the icon, tap Display > Load a progress file and choose that file. The progress is merged; nothing is lost."},
  guide_back: {"vi": "← Quay lại mô hình", "en": "← Back to the model"},
  // Relations tab ("Liên quan"): the Vietnamese labels are the approved mockup's, copied by script
  tab_relations: {"vi": "Liên quan", "en": "Relations"},
  rel_group_joints: {"vi": "Khớp và xương kề bên", "en": "Joints and neighbouring bones"},
  rel_group_ligaments: {"vi": "Dây chằng", "en": "Ligaments"},
  rel_group_muscles: {"vi": "Cơ bám", "en": "Muscles attached"},
  rel_group_nerves: {"vi": "Thần kinh", "en": "Nerves"},
  rel_group_vessels: {"vi": "Mạch máu", "en": "Vessels"},
  rel_group_spaces: {"vi": "Khoang, hố, tuyến", "en": "Spaces and glands"},
  rel_group_clinical: {"vi": "Lâm sàng", "en": "Clinical"},
  rel_more_in_all: {"vi": "+{n} ở Tất cả", "en": "+{n} in All"},
  rel_later: {"vi": "sẽ có sau", "en": "coming later"},
  rel_no3d: {"vi": "chưa có 3D", "en": "not in 3D yet"},
  rel_on_model: {"vi": "Hiện trên mô hình", "en": "Show on model"},
  rel_insertions: {"vi": "Bám tận", "en": "Insertions"},
  rel_origins: {"vi": "Nguyên ủy", "en": "Origins"},
  rel_where: {"vi": "Ở đâu", "en": "Where"},
  rel_other_end: {"vi": "Đầu kia", "en": "Other end"},
  rel_action: {"vi": "Động tác", "en": "Action"},
  rel_show_place: {"vi": "Xem {name} trên xương", "en": "Show {name} on the bone"},
  rel_go: {"vi": "Tới {name}", "en": "Go to {name}"},
  rel_jump_other: {"vi": "{name} (đầu kia) →", "en": "{name} (other end) →"},
  rel_jump: {"vi": "{name} →", "en": "{name} →"},
  rel_back: {"vi": "← {name}", "en": "← {name}"},
  rel_legend_insertion: {"vi": "bám tận", "en": "insertion"},
  rel_legend_origin: {"vi": "nguyên ủy", "en": "origin"},
  rel_legend_joins: {"vi": "xương khớp với {name}", "en": "bones that join the {name}"},
  rel_other_side: {"vi": "{name} bên kia", "en": "the other {name}"},
};

const MODEL_TEXT = {
  region_hip: {"vi": "Hông và mông", "en": "Hip and gluteal region"},
  region_thigh: {"vi": "Đùi", "en": "Thigh"},
  region_knee: {"vi": "Gối", "en": "Knee"},
  region_leg: {"vi": "Cẳng chân", "en": "Leg"},
  region_ankle: {"vi": "Cổ chân", "en": "Ankle"},
  region_foot: {"vi": "Bàn chân", "en": "Foot"},
  group_bones: {"vi": "Xương", "en": "Bones"},
  group_tarsals: {"vi": "Xương cổ chân", "en": "Tarsal bones"},
  group_metatarsals: {"vi": "Xương đốt bàn chân", "en": "Metatarsals"},
  group_phalanges: {"vi": "Xương đốt ngón chân", "en": "Phalanges of the foot"},
  region_all: {"vi": "Cả chân", "en": "Whole limb"},
  view_right: {"vi": "Ngoài", "en": "Lateral"},
  view_left: {"vi": "Trong", "en": "Medial"},
  view_right_full: {"vi": "Nhìn phía ngoài", "en": "Lateral view"},
  view_left_full: {"vi": "Nhìn phía trong", "en": "Medial view"},
  model_label: {"vi": "Chi dưới 3D. Kéo để xoay; trên bàn phím, phím mũi tên để xoay, + hoặc - để phóng to, thu nhỏ.", "en": "3D lower limb. Drag to turn it; on the keyboard, arrow keys turn it and + or - zoom."},
};

let lang = 'vi';
let table = {};

export function initText( uiText, modelStrings = false ) {
  table = { ...EXTRA, ...SECTION_TEXT, ...uiText, ...( modelStrings ? MODEL_TEXT : {} ) };
}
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
