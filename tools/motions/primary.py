"""Each muscle's Play shows its PRIMARY movement only (person, 2026-12-19: "show their primary movement, secondary
movements will be paired with muscles that have primary movements for that movement").

For a muscle listed here, the layer's motions.json keeps in "muscles" only the motions whose id matches the primary
pattern; the rest go to "helps": js/muscle_motion.js plays only "muscles", but a muscle whose "helps" holds a motion
that is playing shortens with it as a helper (the biceps squeezes when the supinator's Play turns the forearm up).
The Play row's words ("labels") then name the primary movement only.
Primary = the main action textbooks give first (Moore's Clinically Oriented Anatomy / TeachMeAnatomy "actions").
Muscles not listed have one movement already. Run after any layer's motions builder:
  python3 tools/motions/primary.py
"""
import json, os, re
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
LAYERS = ['lower_limb_muscles', 'upper_limb_muscles', 'head_muscles', 'neck_muscles', 'back_muscles', 'thorax_muscles', 'pelvic_muscles']  # (trunk_muscles split by textbook region, PR 70)

# muscle base id: (regex on the motion id, vi, en)
PRIMARY = {
    # leg: the long toe muscles move the toes first; the ankle is their help
    'extensor_digitorum_longus': (r'^(mtp|pip|dip)_', 'duỗi bốn ngón chân ngoài', 'extends the lateral four toes'),
    'extensor_hallucis_longus': (r'^(mtp|ip)_1_', 'duỗi ngón chân cái', 'extends the big toe'),
    'flexor_digitorum_longus': (r'^(mtp|pip|dip)_', 'gấp bốn ngón chân ngoài', 'flexes the lateral four toes'),
    'flexor_hallucis_longus': (r'^(mtp|ip)_1_', 'gấp ngón chân cái', 'flexes the big toe'),
    # arm
    # (the pectoralis major and the latissimus dorsi have Plays of their own: tools/motions/shoulder.py, run after this)
    'pectoralis_minor': (r'^sternoclavicular_protraction', 'kéo xương vai ra trước', 'draws the scapula forward'),
    'serratus_anterior': (r'^sternoclavicular_protraction', 'kéo xương vai ra trước, áp vào thành ngực', 'draws the scapula forward against the chest wall'),
    'teres_major': (r'^glenohumeral_adduction', 'khép cánh tay', 'adducts the arm'),
    'coracobrachialis': (r'^glenohumeral_flexion', 'gấp cánh tay', 'flexes the arm'),
    # (the person, 2026-12-22: the movement a muscle is best known for, not the one a textbook lists first)
    'biceps_brachii': (r'^elbow_flexion', 'gấp cẳng tay', 'flexes the forearm'),
    'flexor_carpi_radialis': (r'^radiocarpal_flexion', 'gấp bàn tay ở cổ tay', 'flexes the hand at the wrist'),
    'flexor_carpi_ulnaris': (r'^radiocarpal_flexion', 'gấp bàn tay ở cổ tay', 'flexes the hand at the wrist'),
    'extensor_carpi_radialis_longus': (r'^radiocarpal_extension', 'duỗi bàn tay ở cổ tay', 'extends the hand at the wrist'),
    'extensor_carpi_radialis_brevis': (r'^radiocarpal_extension', 'duỗi bàn tay ở cổ tay', 'extends the hand at the wrist'),
    'extensor_carpi_ulnaris': (r'^radiocarpal_extension', 'duỗi bàn tay ở cổ tay', 'extends the hand at the wrist'),
    # neck
    'rectus_capitis_posterior_major': (r'_extension$', 'ngửa đầu', 'extends the head'),
    # trunk
    'trapezius': (r'^sternoclavicular_elevation', 'nâng vai', 'elevates the shoulder'),
    'rhomboid_major': (r'^sternoclavicular_retraction', 'kéo xương vai vào trong, về phía cột sống', 'draws the scapula back towards the spine'),
    'rhomboid_minor': (r'^sternoclavicular_retraction', 'kéo xương vai vào trong, về phía cột sống', 'draws the scapula back towards the spine'),
    'levator_scapulae': (r'^sternoclavicular_elevation', 'nâng xương vai', 'elevates the scapula'),
    'semispinalis': (r'_extension$', 'duỗi cột sống và ngửa đầu', 'extends the spine and the head'),
    'external_oblique': (r'_rotation_', 'xoay thân sang bên đối diện', 'rotates the trunk to the other side'),
}

# a share of the played turn, where the whole of it drives one bone into another (tools/motions/clip_check.py):
# the clavicle pulled down by the subclavius carries the scapula, whose lower angle (rigid here; it glides in life)
# ran 4.6 mm into the 7th rib at the full 8 degrees; half of it stays clear
# the adductor hallucis draws the big toe to the second toe: at the full 10 degrees the toe ran into it, so it stops
# at three quarters, where the two meet
# the big toe's flexors bend it at its knuckle: past about 21 of the 30 degrees the base of its first phalanx ran into
# the sesamoid bones under the metatarsal head (they sit in the flexor hallucis brevis tendons and glide in life)
# the external intercostals lift the ribs: at the full 8 degrees the second rib touched the underside of the clavicle
# (0.5 mm), which in life rises a little with the sternum; nine tenths stays clear
# the digastric opens the mouth: past about four fifths of the 33 degrees the chin's inner side reached the hyoid bone
# (held still here; in life the infrahyoid muscles hold it and it moves a little)
# the abductor hallucis draws the big toe away from the second toe: at the full turn the base of its first phalanx
# pressed the sesamoid bones (0.6 mm; they glide in life); four fifths stays clear
# the splenius turns the head and neck: at the full turn the facets of C6 slid 1.9 mm into C7 (the joint's cartilage
# and capsule give in life, rigid meshes here); three quarters stays within the joint check
# the rhomboids pull the shoulder back: past about 7 of the 20 degrees the clavicle's middle met the first two ribs
# (the space between clavicle and first rib closes as the shoulders are braced back in life too: the costoclavicular
# or "military brace" test, Wikipedia "Thoracic outlet syndrome"); a third stays clear
SCALE = {'rhomboid_major': 0.35, 'rhomboid_minor': 0.35, 'abductor_hallucis': 0.8, 'splenius_capitis': 0.75, 'splenius_cervicis': 0.75, 'digastric': 0.8, 'external_intercostals': 0.9, 'subclavius': 0.5, 'adductor_hallucis': 0.75, 'flexor_hallucis_brevis': 0.7, 'flexor_hallucis_longus': 0.7}


def run():
    for L in LAYERS:
        p = os.path.join(ROOT, f'content/{L}/motions.json')
        if not os.path.exists(p): continue
        d = json.load(open(p, encoding='utf-8'))
        mus, helps, labels = d['muscles'], d.get('helps', {}), d.setdefault('labels', {})
        for pid in list(mus):
            base = re.sub(r'_[rl]$', '', pid[len('muscle.'):])
            if base not in PRIMARY: continue
            rx, vi, en = PRIMARY[base]
            allm = list(dict.fromkeys(mus[pid] + helps.get(pid, [])))
            keep = [m for m in allm if re.search(rx, m)]
            assert keep, (L, pid, rx, allm)
            mus[pid] = keep
            rest = [m for m in allm if m not in keep]
            if rest: helps[pid] = rest
            else: helps.pop(pid, None)
            labels[pid] = {'vi': vi, 'en': en}
        if helps: d['helps'] = helps
        for pid in mus:
            base = re.sub(r'_[rl]$', '', pid[len('muscle.'):])
            if base in SCALE: d.setdefault('scale', {})[pid] = SCALE[base]
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(L, 'helpers', len(helps))


if __name__ == '__main__':
    run()
