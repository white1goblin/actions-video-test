# Ghost Run dialogue: one table shared by the picture (mouth flaps) and the sound mix.
# (id, who, text, delivery, start_frame). Audio: bundles/voxel/ghost_vo/<id>.wav (Gemini TTS, 24 kHz mono, trimmed).
# PIP = voice Sadachbia, NOVA = voice Autonoe. BOTH = both voices mixed.
# VO_LEN (seconds, measured after trimming) lives in vx_ghost_vo_len.py so frame ranges can be derived without reading wavs.
LINES = [
    # 1 HOOK
    ("L01", "NOVA", "It just jumped into NOTHING!", "panicked, shouting over rushing wind", 24),
    ("L02", "PIP", "Then so do we!", "reckless, excited battle cry", 84),
    # 3 GATE
    ("L03", "PIP", "Today, my name goes on that board!", "proud, cocky, bouncy show-off", 186),
    ("L04", "NOVA", "You fell off the first block yesterday.", "dry, deadpan, unimpressed", 258),
    ("L05", "PIP", "Warm-up fall.", "quick, totally unbothered, a bit smug", 324),
    ("L06", "NOVA", "Ghost Gate. Shows the fastest run ever. Ghosts show where you went... not what you built.", "reading a sign aloud, clear and careful, slightly curious", 378),
    # 4 PIP-JUMP
    ("L07", "PIP", "Boring. Watch THIS.", "bored then show-off excited", 520),
    ("L08", "PIP", "Pip-jump! Trademark!", "triumphant, posing, delighted with himself", 650),
    # 5 SLIME
    ("L09", "NOVA", "Keep those. We might need them.", "laughing hard while talking, warm, to the viewer", 826),
    # 5b GATE GHOST
    ("L10", "PIP", "Great. A ghost show-off.", "grumpy, sarcastic, jealous", 960),
    # 5c SUN
    ("L11", "NOVA", "Sunset reset. Ten minutes, or the whole course disappears. With us on it.", "urgent, serious, a little scared", 1028),
    # 6 RAINBOW
    ("L12", "PIP", "Easy.", "cocky, casual", 1280),
    ("L13", "PIP", "Easier!", "even cockier, sing-song", 1330),
    ("L14", "PIP", "Whoa-oa-oa!", "falling, surprised yell", 1400),
    ("L15", "NOVA", "That one was a carpet.", "deadpan, dry", 1442),
    ("L16", "PIP", "It was a SNEAKY carpet!", "indignant, offended", 1506),
    ("L17", "PIP", "Is the ghost... judging me?", "suspicious, half offended, slow", 1570),
    # 7 ICE + LADDERS
    ("L18", "PIP", "Shortcut! Leaders take shortcuts.", "confident, bossy", 1650),
    ("L19", "NOVA", "The ghost didn't go that way.", "warning, firm, annoyed", 1726),
    ("L20", "PIP", "The ghost is slow!", "dismissive, cocky", 1780),
    ("L21", "PIP", "Whoa whoa whoa!", "sliding out of control, panicked", 1830),
    ("L22", "PIP", "You never take a risk!", "frustrated, arguing loudly", 2030),
    ("L23", "NOVA", "You never take a NO!", "snapping back, sharp, annoyed", 2076),
    # 8 MIDPOINT
    ("L24", "NOVA", "Tomorrow? How can the fastest run be from tomorrow?", "puzzled, slowly realising", 2350),
    ("L25", "NOVA", "Wait... that's YOU. The ghost is you. From tomorrow.", "amazed, whispery then excited, to the viewer", 2560),
    ("L26", "PIP", "So it already knows the way!", "excited realisation", 2686),
    ("L27", "NOVA", "Which means it's been trying to help us this whole time.", "gentle, pointed", 2750),
    ("L28", "PIP", "...And I kept ignoring it.", "small, guilty, quiet", 2828),
    # 9 CRUMBLE
    ("L29", "PIP", "Jump on three! One, two...", "running, breathless, rushing", 2880),
    ("L30", "NOVA", "You jumped on two!", "running, outraged", 2962),
    ("L31", "PIP", "Two is basically three!", "running, cheeky", 3004),
    ("L32", "NOVA", "Pip!", "scared scream, slipping", 3062),
    ("L33", "PIP", "Got you!", "straining hard, determined", 3090),
    ("L34", "NOVA", "No... it's gone.", "shocked, breathless whisper", 3370),
    # 10 LOW POINT
    ("L35", "NOVA", "One heart left.", "quiet, worried, soft", 3440),
    ("L36", "PIP", "It fell. Even tomorrow-us doesn't make it.", "sad, quiet, defeated", 3540),
    ("L37", "PIP", "I just wanted my name on that board. I didn't care if you were on it too.", "honest, ashamed, quiet confession", 3630),
    ("L38", "NOVA", "I know.", "soft, kind", 3772),
    ("L39", "NOVA", "Your Pip-jump is still kind of amazing, though.", "warm, teasing a little, comforting", 3810),
    ("L40", "PIP", "...Thanks.", "small, touched, almost smiling", 3910),
    # 11 CLIMAX
    ("L41", "NOVA", "Wait. The sign. Ghosts show where you WENT... not what you BUILT.", "sudden realisation, building excitement", 3950),
    ("L42", "PIP", "So?", "confused", 4078),
    ("L43", "NOVA", "So it didn't jump into nothing. It jumped onto something we haven't built yet!", "excited, fast, triumphant", 4096),
    ("L44", "NOVA", "Hey, you! The bouncy block! Right at the edge!", "shouting to the viewer, urgent, pointing", 4204),
    ("L45", "NOVA", "Slime for distance, then the Pip-jump around that last post.", "quick, commanding, planning", 4300),
    ("L46", "PIP", "My trick? You actually want my trick?", "surprised, touched, delighted", 4390),
    ("L47", "NOVA", "Don't make it weird.", "dry, embarrassed, quick", 4462),
    ("L48", "BOTH", "GO GO GO!", "shouting together, urgent, excited", 4494),
    ("L49", "PIP", "Wahoooo!", "flying through the air, thrilled", 4545),
    # 12 RESOLUTION
    ("L50", "PIP", "Our name. On the board.", "awed, breathless, happy", 4706),
    ("L51", "NOVA", "OUR name.", "warm, proud, correcting him gently", 4770),
    ("L52", "NOVA", "Oh. So that's how you become the ghost.", "amazed, soft, to the viewer", 4812),
    # 13 BUTTON
    ("L53", "PIP", "Do we really yell that much?", "embarrassed, watching", 4885),
    ("L54", "NOVA", "Every day.", "deadpan, instant", 4940),
    ("L55", "BOTH", "Don't. You. Dare.", "slow, warning, staring at the viewer", 4978),
]
VOICE = {"PIP": "Sadachbia", "NOVA": "Autonoe"}
CHAR = {"PIP": "Pip, a 10-year-old boy, energetic show-off", "NOVA": "Nova, a 10-year-old girl, lively and warm but sharp-tongued"}
