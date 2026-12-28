"""Ligaments of the skull (thread "Add ligaments to the whole body", 2026-12-18): the temporomandibular joint (TMJ)
and the stylohyoid and pterygospinous ligaments. Both sides real (_r, _l).

Names: the skull's own checked names (VTT: bao khớp, đĩa khớp, dây chằng ngoài; the app's checked
"dây chằng bướm – hàm dưới", "trâm – hàm dưới", "trâm – móng"); pterygospinous built from the checked bone names (draft).
Grouping: TeachMeAnatomy and Kenhub list the capsule, disc, lateral, sphenomandibular and stylomandibular ligaments
with the TMJ; the skull's data already says so (part_of joint.temporomandibular).
"""
from common import S, wp

MID, BONES_REGION = 'skull_ligaments', 'skull'
DATA_VERSION = '2026-12-23.1'   # points that stood out of the bone moved in
TITLE = ('Dây chằng đầu mặt', 'Ligaments of the skull')
TIPS_SEARCHED = ['tma-temporomandibular-joint', 'kh-the-temporomandibular-joint', 'wp-stylohyoid-ligament', 'wp-pterygospinous-ligament']
TMA, KH = 'tma-temporomandibular-joint', 'kh-the-temporomandibular-joint'

TREE = {
    'facial_skeleton': [('joint.temporomandibular', None, None,
                         ['tmj_capsule', 'tmj_disc', 'lateral_temporomandibular', 'sphenomandibular', 'stylomandibular'])],
    'neurocranium': [(None, None, None, ['pterygospinous'])],
    'neck': [(None, None, None, ['stylohyoid'])],
}

L = {
    'tmj_capsule': dict(
        known=True, la='capsula articularis', bones=['temporal_bone', 'mandible'],
        A=('The capsule is attached to the margins of the mandibular fossa, encloses the articular tubercle of the temporal bone and is attached below to the neck of the mandible.',
           'Bao khớp bám vào bờ hố hàm dưới, bọc quanh củ khớp xương thái dương và bám vào cổ xương hàm dưới.', [KH, TMA],
           ['temporal_bone.mandibular_fossa', 'temporal_bone.articular_tubercle', 'mandible.neck']),
        F=('It is loose, so the jaw can glide forward; its outer part thickens into the lateral ligament.',
           'Bao khớp lỏng nên hàm dưới có thể trượt ra trước; phần ngoài của bao dày lên tạo thành dây chằng ngoài.', [KH, TMA])),
    'tmj_disc': dict(
        known=True, la='discus articularis', bones=['temporal_bone', 'mandible'],
        A=('The articular disc lies between the head of the mandible and the mandibular fossa; its margins are attached to the capsule.',
           'Đĩa khớp nằm giữa chỏm xương hàm dưới và hố hàm dưới; bờ đĩa dính vào bao khớp.', [KH, 'wp-articular-disk-of-the-temporomandibular-joint'],
           ['mandible.head', 'temporal_bone.mandibular_fossa']),
        F=('It divides the joint into an upper and a lower cavity, each with its own synovial membrane.',
           'Đĩa khớp chia khớp thành ổ khớp trên và ổ khớp dưới, mỗi ổ có màng hoạt dịch riêng.', [KH, 'wp-articular-disk-of-the-temporomandibular-joint'])),
    'lateral_temporomandibular': dict(
        known=True, la='lig. laterale', bones=['temporal_bone', 'mandible'],
        A=('The lateral ligament is the thickened lateral part of the capsule, running from the articular tubercle to the neck of the mandible.',
           'Dây chằng ngoài là phần dày lên ở mặt ngoài bao khớp, đi từ củ khớp tới cổ xương hàm dưới.', [TMA, KH], ['temporal_bone.articular_tubercle', 'mandible.neck']),
        F=('It reinforces the joint laterally and helps to prevent posterior dislocation of the mandible.',
           'Dây chằng tăng cường phía ngoài khớp và góp phần ngăn trật khớp ra sau.', [TMA, KH])),
    'sphenomandibular': dict(
        known=True, la='lig. sphenomandibulare', bones=['sphenoid_bone', 'mandible'],
        A=('The sphenomandibular ligament runs from the spine of the sphenoid bone to the lingula of the mandible, on the medial side of the joint.',
           'Dây chằng bướm – hàm dưới đi từ gai xương bướm tới lưỡi xương hàm dưới, ở phía trong khớp.', [KH, 'wp-sphenomandibular-ligament', TMA],
           ['sphenoid_bone.spine', 'mandible.lingula']),
        F=('It lies on the medial side of the joint, separate from the capsule, and is an accessory (extrinsic) ligament of the joint.',
           'Dây chằng nằm ở phía trong khớp, tách rời bao khớp, là dây chằng phụ (ngoài bao) của khớp.', [KH, 'wp-sphenomandibular-ligament'])),
    'stylomandibular': dict(
        known=True, la='lig. stylomandibulare', bones=['temporal_bone', 'mandible'],
        A=('The stylomandibular ligament runs from the styloid process of the temporal bone to the angle and posterior border of the mandible.',
           'Dây chằng trâm – hàm dưới đi từ mỏm trâm xương thái dương tới góc và bờ sau xương hàm dưới.', [KH, 'wp-stylomandibular-ligament'],
           ['temporal_bone.styloid_process', 'mandible.angle']),
        F=('It is a thickened band of fascia and only an accessory (extrinsic) ligament of the joint.',
           'Dây chằng là một dải mạc dày lên, chỉ là dây chằng phụ (ngoài bao) của khớp.', ['wp-stylomandibular-ligament', KH, TMA])),
    'stylohyoid': dict(
        known=True, la='lig. stylohyoideum', bones=['temporal_bone', 'hyoid_bone'],
        A=('The stylohyoid ligament runs from the tip of the styloid process of the temporal bone to the lesser horn of the hyoid bone.',
           'Dây chằng trâm – móng đi từ đỉnh mỏm trâm xương thái dương tới sừng nhỏ xương móng.', ['wp-stylohyoid-ligament', 'els-stylohyoid'],
           ['temporal_bone.styloid_process', 'hyoid_bone.lesser_horn']),
        F=('It helps to suspend the hyoid bone and gives origin to the uppermost fibres of the middle pharyngeal constrictor.',
           'Dây chằng góp phần treo xương móng và là nguyên ủy của những thớ cao nhất của cơ khít hầu giữa.', ['els-stylohyoid', 'wp-stylohyoid-ligament'])),
    'pterygospinous': dict(
        vi='dây chằng chân bướm – gai', en='pterygospinous ligament', la='lig. pterygospinale', draft=True, bones=['sphenoid_bone'],
        A=('The pterygospinous ligament runs from the posterior border of the lateral pterygoid plate to the spine of the sphenoid bone.',
           'Dây chằng chân bướm – gai đi từ bờ sau mảnh ngoài chân bướm tới gai xương bướm.', ['wp-pterygospinous-ligament', 'els-pterygospinous'],
           ['sphenoid_bone.lateral_pterygoid_plate', 'sphenoid_bone.spine']),
        F=('It is sometimes ossified; it then completes a foramen through which branches of the mandibular nerve pass to the muscles of mastication.',
           'Dây chằng đôi khi cốt hóa; khi đó dây chằng khép kín một lỗ cho các nhánh của thần kinh hàm dưới đi tới các cơ nhai.', ['wp-pterygospinous-ligament', 'els-pterygospinous'])),
}

SOURCES = [
    S('els-stylohyoid', 'Stylohyoid ligament (Elsevier Complete Anatomy)', 'elsevier',
      'https://elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-head-neck/stylohyoid-ligament/20695'),
    S('els-pterygospinous', 'Pterygospinous ligament (Elsevier Complete Anatomy)', 'elsevier',
      'https://www.elsevier.com/resources/anatomy/connective-tissue/connective-tissue-of-head-neck/pterygospinous-ligament-left/21651'),
] + wp('Articular disk of the temporomandibular joint', 'Sphenomandibular ligament', 'Stylomandibular ligament', 'Stylohyoid ligament', 'Pterygospinous ligament')
