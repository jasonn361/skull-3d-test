"""The two tones of the ligament layer. A joint capsule is a bag round the whole joint and most of a joint's ligaments lie on it: in one tone the two run together into one gray shape
(the person, 2026-12-22: "a gray blob in the hands"). So the capsule is a darker blue gray and what lies on it stays pale. Joint cartilage is a light blue of its own (#9FD0E6)."""
NATURAL = '#C9D0D2'   # ligaments, membranes, discs: a silvery white, set apart from the cream of bone
CAPSULE = '#93A9B8'


def tone(key):
    """key: the part's id"""
    return CAPSULE if 'capsule' in key else NATURAL
