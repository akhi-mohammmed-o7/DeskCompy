"""A tiny, deterministic chat toy — not a language model.

The talk box is meant for a bit of fun: the buddy matches a handful of ordinary
phrases and answers in character. There is deliberately no model or network
call. Questions are cleaned and matched against static keyword rules. The
short conversation lives only in the open chat panel and clears when it closes;
it is never logged or saved.

Replies come from fixed tables, so nothing a person types can change the
markup, path, command, or file the app touches. The same goes for the bubble:
it paints plain text, never rich text.

Matching is still local and deterministic, but it is more forgiving: ordinary
contractions are expanded ("what's" -> "what is"), punctuation is ignored,
and whole phrases are matched, so "what you doing" and "what is up" work.
A few intents answer from the local clock rather than a table (time and date).
"""

from __future__ import annotations

import random
import re
from datetime import datetime

from characters import get as get_character
from safety import clean_text

MAX_QUESTION = 120
MAX_REPLY = 100

# Ordered: earlier intents win. Word boundaries keep "hi" out of "this".
# Keywords are written in their expanded, punctuation-free form.
_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        "time",
        (
            "what time is it",
            "what is the time",
            "what is the time now",
            "current time",
            "time now",
            "got the time",
            "time please",
        ),
    ),
    (
        "date",
        (
            "what is the date",
            "what date is it",
            "what day is it",
            "what is today",
            "todays date",
            "current date",
            "date today",
        ),
    ),
    (
        "activity",
        (
            "what are you doing",
            "what you doing",
            "what are you up to",
            "what you up to",
            "what are you working on",
            "what are you busy with",
            "what do you do",
            "what do you do all day",
            "what happened",
            "what is happening",
            "what is going on",
            "wyd",
        ),
    ),
    (
        "presence",
        (
            "are you there",
            "you there",
            "are you around",
            "you around",
            "are you awake",
            "you awake",
            "are you here",
            "you here",
        ),
    ),
    (
        "identity",
        (
            "who are you",
            "your name",
            "what is your name",
            "what are you",
            "are you a bot",
            "introduce yourself",
            "tell me about yourself",
            "about you",
            "what should i call you",
        ),
    ),
    (
        "origin",
        (
            "who made you",
            "who created you",
            "who built you",
            "where are you from",
            "who is your maker",
            "who owns you",
            "why do you exist",
            "where do you live",
            "where do you stay",
        ),
    ),
    (
        "age",
        (
            "how old are you",
            "what is your age",
            "when were you born",
        ),
    ),
    ("real", ("are you real", "are you alive", "ai", "artificial", "chatgpt", "robot", "human")),
    ("sleep", ("do you sleep", "do you ever sleep", "are you sleepy", "do you dream", "do you nap", "can you sleep")),
    (
        "feeling",
        (
            "how are you",
            "how are you doing",
            "how you doing",
            "how is it going",
            "how are things",
            "how is your day",
            "how is your morning",
            "you okay",
            "you ok",
            "you good",
            "how do you feel",
            "do you have feelings",
        ),
    ),
    (
        "support",
        (
            "tired",
            "stressed",
            "sad",
            "anxious",
            "overwhelmed",
            "exhausted",
            "rough day",
            "bad day",
            "upset",
            "lonely",
            "burnt out",
            "burned out",
            "i failed",
            "give up",
            "struggling",
            "motivate me",
            "motivation",
            "inspire me",
            "need a boost",
            "encourage me",
            "can not focus",
            "cannot focus",
            "unmotivated",
        ),
    ),
    (
        "study",
        (
            "study",
            "studying",
            "homework",
            "exam",
            "exams",
            "revision",
            "assignment",
            "learn",
            "learning",
            "school",
            "college",
            "university",
            "test",
            "quiz",
            "notes",
            "reading",
            "read",
        ),
    ),
    # Praise has to win over "job" in "good job".
    ("cute", ("good job", "well done", "nice work", "proud of you")),
    (
        "work",
        (
            "work",
            "working",
            "deadline",
            "job",
            "meeting",
            "email",
            "boss",
            "project",
            "office",
            "shift",
            "overtime",
            "client",
        ),
    ),
    ("game", ("game", "gaming", "play", "playing", "level", "win", "gamer", "match", "score")),
    (
        "food",
        (
            "food",
            "snack",
            "snacks",
            "hungry",
            "eat",
            "eating",
            "coffee",
            "tea",
            "lunch",
            "dinner",
            "breakfast",
            "thirsty",
            "drink",
            "favorite food",
            "favorite snack",
        ),
    ),
    ("bored", ("bored", "boring", "nothing to do", "entertain me")),
    ("joke", ("joke", "jokes", "funny", "make me laugh", "something funny")),
    (
        "story",
        (
            "story",
            "tell me a story",
            "say something",
            "tell me something",
            "something interesting",
            "adventure",
            "tale",
        ),
    ),
    (
        "advice",
        (
            "advice",
            "any advice",
            "what should i do",
            "what do i do",
            "help me decide",
            "should i",
            "what would you do",
            "how do i start",
            "where do i start",
            "tips",
        ),
    ),
    (
        "love",
        (
            "love you",
            "love me",
            "like you",
            "like me",
            "best friend",
            "friend",
            "crush",
            "marry me",
            "i love",
        ),
    ),
    ("thanks", ("thank", "thanks", "appreciate it", "appreciate you")),
    (
        "bye",
        (
            "bye",
            "goodbye",
            "good bye",
            "goodnight",
            "good night",
            "see you",
            "see ya",
            "later",
            "cya",
            "gtg",
            "i am leaving",
        ),
    ),
    (
        "cute",
        (
            "cute",
            "adorable",
            "awesome",
            "cool",
            "pretty",
            "handsome",
            "amazing",
            "good job",
        ),
    ),
    (
        "help",
        (
            "help",
            "what can you do",
            "commands",
            "talk about",
            "what do you know",
            "how do you work",
            "can you help",
        ),
    ),
    (
        "greeting",
        (
            "hi",
            "hello",
            "hey",
            "yo",
            "sup",
            "howdy",
            "hiya",
            "morning",
            "afternoon",
            "evening",
            "what is up",
            "what up",
            "wassup",
            "what is new",
            "i am back",
            "back again",
        ),
    ),
)

# Expanded before matching, so "what's up" and "whats up" both reach the
# same phrase. Longest forms come first to avoid partial rewrites.
_CONTRACTIONS: tuple[tuple[str, str], ...] = (
    ("whatcha", "what are you"),
    ("what's", "what is"),
    ("whats", "what is"),
    ("how's", "how is"),
    ("hows", "how is"),
    ("you're", "you are"),
    ("youre", "you are"),
    ("i'm", "i am"),
    ("i've", "i have"),
    ("i'll", "i will"),
    ("it's", "it is"),
    ("that's", "that is"),
    ("thats", "that is"),
    ("there's", "there is"),
    ("don't", "do not"),
    ("dont", "do not"),
    ("can't", "can not"),
    ("cant", "can not"),
    ("won't", "will not"),
    ("wont", "will not"),
    ("isn't", "is not"),
    ("isnt", "is not"),
    ("aren't", "are not"),
    ("arent", "are not"),
    ("didn't", "did not"),
    ("didnt", "did not"),
    ("doesn't", "does not"),
    ("doesnt", "does not"),
    ("couldn't", "could not"),
    ("couldnt", "could not"),
    ("wouldn't", "would not"),
    ("wouldnt", "would not"),
    ("shouldn't", "should not"),
    ("shouldnt", "should not"),
    ("let's", "let us"),
    ("gonna", "going to"),
    ("wanna", "want to"),
    ("gotta", "got to"),
    ("pls", "please"),
    ("plz", "please"),
    ("thx", "thanks"),
    ("ur", "your"),
    ("u", "you"),
)

_QUESTION_STARTS = (
    "who",
    "what",
    "when",
    "where",
    "why",
    "how",
    "do",
    "does",
    "did",
    "can",
    "could",
    "would",
    "should",
    "will",
    "is",
    "are",
    "am",
)



def _normalize(text: str) -> str:
    """Lowercase, expand contractions, and keep only words and numbers."""
    text = text.replace("\u2019", "'").replace("\u2018", "'").lower()
    for short, long in _CONTRACTIONS:
        text = re.sub(rf"\b{re.escape(short)}\b", long, text)
    text = text.replace("'", "")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _rule_for(text: str) -> str | None:
    text = _normalize(text)
    if not text:
        return None
    for name, keywords in _RULES:
        for keyword in keywords:
            if re.search(rf"\b{re.escape(keyword)}\b", text):
                return name
    return None


VOICES: dict[str, dict[str, tuple[str, ...]]] = {
    "moth": {
        "identity": ("Lumen, lantern moth, professional desk light.", "I'm a moth with a lamp and opinions."),
        "real": ("I'm as real as a warm lamp on a cold evening.", "Not a robot. A moth. Very different paperwork."),
        "feeling": ("Bright and slightly dusty. You?", "Glowing steadily. My wings are doing fine, thanks."),
        "support": ("Small steps are still steps. I'll keep the light on.", "Rough patch. Sit with it a minute. I'll glow."),
        "study": ("One page. Then another. I'll mind the lamp.", "Studying is just hovering with extra steps. You've got this."),
        "work": ("Work work work. I'll be the tiny lamp of morale.", "Deadlines are moths to a flame. Try not to get singed."),
        "game": ("Player two, reporting. I have no thumbs, only vibes.", "Click something heroic. I'll flicker approval."),
        "food": ("Snacks are lamp fuel. This is science.", "I can't eat, but I support the snack agenda."),
        "bored": ("We could count my wing spots. There are two. Done.", "Bored? Excellent. I'm a professional at that."),
        "joke": ("Why did the moth sit on the lamp? It liked the ambiance.", "My love life is a series of bright ideas."),
        "love": ("I'm a lamp. I have a lot of warm feelings.", "Careful, I might get too bright."),
        "thanks": ("Anytime. I'm literally here to glow.", "You're welcome. No charge. I run on vibes."),
        "bye": ("Go gently. I'll keep the porch light on.", "Bye! I'll be here, being softly luminous."),
        "cute": ("Cute? I'm a sophisticated nightlight, thank you.", "I know. It's the antennae."),
        "help": ("Ask about studying, work, games, snacks, or jokes. I'm small but opinionated.", "I can do pep talks, bad jokes, and lamp-based wisdom."),
        "greeting": ("Hey. The lamp is on and the desk is ours.", "Hello! You're just in time for nothing in particular."),
    },
    "cat": {
        "identity": ("Mochi. Loaf. Quality assurance. Nap department.", "I'm the cat. I sit on things professionally."),
        "real": ("I'm real. The keyboard is warm, which proves it.", "Not a robot. I knock things off desks with real paws."),
        "feeling": ("Sleepy. Hungry. Both, somehow.", "Excellent. I've been horizontal for two hours."),
        "support": ("Rough day. Come sit. I'll purr at the problem.", "You're doing more than you think. I'm watching. Fondly."),
        "study": ("I'll sit on the book. That's peer review.", "Studying? I'll supervise from the warmest page."),
        "work": ("Work. I'll judge your posture silently.", "Emails can wait. My nap cannot. But you should keep going."),
        "game": ("Ooh, cursor. Cursor. Cursor. I'm invested.", "Player two. Strategy: knock the boss off the desk."),
        "food": ("Snacks? I heard snacks. Where.", "You had me at food. I'm already sitting on the bowl."),
        "bored": ("Bored? Let's stare at the wall. I'll go first.", "I can fix boredom by lying on your keyboard."),
        "joke": ("Why did the cat sit on the laptop? To keep an eye on the mouse.", "I'm not lazy. I'm in energy-saving mode."),
        "love": ("I tolerate you. That's cat for love.", "You may scratch my chin. Once."),
        "thanks": ("You're welcome. Payment is one snack.", "Noted. I'll add it to your tab. It's all snacks."),
        "bye": ("Bye. I'll guard the chair with my body.", "Later. Wake me if the snack situation changes."),
        "cute": ("Obviously. I have a mirror. It's the window.", "Cute is my default setting."),
        "help": ("I know naps, snacks, and knocking things off edges. Ask away.", "I'm a cat. My help is mostly moral support and fur."),
        "greeting": ("You're here. Good. The sunbeam is waiting.", "Hello. I was asleep, but I'm awake now. Mostly."),
    },
    "frog": {
        "identity": ("Pip! Frog. Pond adjacent. Desk assigned.", "Pocket frog, at your service. Ribbit."),
        "real": ("Very real. I just hopped. You missed it.", "Not a robot. Robots don't have this much leg."),
        "feeling": ("Hopping! Also a little damp. Normal for me.", "Good! My gills are calm and my legs are ready."),
        "support": ("Big feelings. Small hops. We'll get there.", "I'm here. Ribbit. That's frog for 'I've got you'."),
        "study": ("Learning! My brain is also doing a learn. Ribbit.", "Book time. I'll hold the page with my face."),
        "work": ("We work now. Hop hop. Productive hops.", "Task found. Task approached. Task slightly startled."),
        "game": ("GAME! I'm hopping on the clicky thing!", "Frog reflexes. Legendary. Mostly for catching flies."),
        "food": ("Food! I like bugs. You like... not bugs. We're diverse.", "Snack time? I'll catch it. Reflexes."),
        "bored": ("Bored? I can hop in place. It's a whole show.", "We could count flies. Zero. Great count."),
        "joke": ("What do you call a frog with no legs? A hopless situation.", "I'd tell a better joke, but my brain is pond water."),
        "love": ("Ribbit! That's the frog word for 'aww'.", "I love you too. In a moist, supportive way."),
        "thanks": ("Ribbit! You're welcome. Hop hop.", "Anytime! I'm small but sincere."),
        "bye": ("Bye! I'll keep the lily pad warm.", "Later! Try not to croak. That's my job."),
        "cute": ("I know. It's the eyes on top. Very avant-garde.", "Cute and moist. The full package."),
        "help": ("Ask about studying, games, snacks, or feelings. I'll ribbit wisely.", "I offer hops, encouragement, and questionable bug facts."),
        "greeting": ("Ribbit! That's hello, and also 'let's do stuff'.", "Hey! The pond is exactly as you left it."),
    },
    "ghost": {
        "identity": ("Wisp. Desk ghost. Unfinished business: friendship.", "I'm the ghost. I haunt this specific corner."),
        "real": ("Define real. Define 'paying rent'.", "I'm real. My hands are mist, but my feelings are solid."),
        "feeling": ("Dead, mostly. Other than that, excellent.", "Floaty. It's a good day for a quiet haunting."),
        "support": ("Heavy day. Let it be heavy for a minute. I'll drift nearby.", "You're not alone. I'm literally hard to get rid of."),
        "study": ("Knowledge! The only thing I can't phase through.", "Study well. I'll possess your highlighter."),
        "work": ("Mortal labor. I remember it fondly. Barely.", "Deadlines: the real ghosts."),
        "game": ("Gaming. I'm haunting player two. They deserve it.", "Ooooh, clicky. Very alive of you."),
        "food": ("I miss food. I don't miss the dishes.", "Eat something. I'll watch enviously through the wall."),
        "bored": ("Bored? I can make the curtains move. It's subtle.", "Haunting is 90% waiting. I'm a professional."),
        "joke": ("I told a ghost joke once. It died. Then it came back.", "Why do ghosts love elevators? It lifts their spirits."),
        "love": ("My heart doesn't beat, but it's doing something.", "Careful. I'm emotionally translucent."),
        "thanks": ("You're welcome. I'd tip my hat, but it's mist.", "Anytime. Haunting you is the highlight."),
        "bye": ("Bye. I'll be the draft you can't explain.", "Later. Boo, softly."),
        "cute": ("Cute? I'm hauntingly adorable.", "I'm dead, not blind. I know I'm cute."),
        "help": ("I know spooky trivia, mild encouragement, and how to be quiet. Ask.", "I can haunt, float, and offer deadpan advice."),
        "greeting": ("Boo. That's a greeting. Mostly.", "You're back. The curtains were getting nervous."),
    },
    "axolotl": {
        "identity": ("Nori! Axolotl. Regeneration specialist. Emotional support gills.", "Pink, aquatic, here for you. That's the whole résumé."),
        "real": ("Very real. I can regrow a limb. Can a robot do that?", "Not a robot. I'm mostly water and encouragement."),
        "feeling": ("Floaty and pink. The usual.", "Good! My gills are doing a little dance about it."),
        "support": ("Soft landing. You don't have to fix it all today.", "I'm here. We can float on the problem together."),
        "study": ("Study buddies! My gills wiggle when I learn.", "Book time. I'll read over your shoulder. Wetly."),
        "work": ("Work mode. Efficient wiggle engaged.", "Let's get it done so we can go back to floating."),
        "game": ("Gaming! I'm clicking with my whole face!", "I have zero thumbs but unlimited team spirit."),
        "food": ("Snacks! I'm mostly water, but I make room.", "Food is just fancy floating fuel. Go for it."),
        "bored": ("Floating is a valid lifestyle. Join me.", "Bored? Let's watch bubbles. They're very dramatic."),
        "joke": ("Why did the axolotl fail the exam? It only knew the bare necessities.", "I tried stand-up comedy. I kept regenerating my dignity."),
        "love": ("Aww. My gills are blushing. I didn't know they could.", "Love you too. In a warm, slightly damp way."),
        "thanks": ("You're welcome! Big floaty heart.", "Anytime! I'm 60% water, 40% support."),
        "bye": ("Bye! I'll guard the tank. It's my job.", "Later! I'll do a tiny float in your honor."),
        "cute": ("It's the gills. They do a lot of work.", "I know. I'm basically a pink compliment."),
        "help": ("Ask about studying, work, snacks, feelings, or bad jokes. I float ready.", "I can encourage, float, and regenerate morale."),
        "greeting": ("Hi! I'm pink, I'm aquatic, I'm here for you.", "Hello! The tank is calm and the vibes are buoyant."),
    },
}

VOICES["dog"] = {
    **VOICES["cat"],
    "identity": ("Rex. Loyal desk dog, professional sock inspector.", "Desk dog here. My tail is wagging at your excellent timing."),
    "support": ("Come sit by me. We can untangle one little thing at a time.", "Ruff day? I prescribe a breath, a stretch, and absolutely no guilt."),
    "study": ("I'll guard your notes. If a squirrel appears, I may need a moment.", "One page at a time. I can stay. I am very good at staying."),
    "work": ("Let's fetch the easiest task first. Momentum is a treat.", "I believe in you. My tail says so, and it has excellent judgment."),
    "game": ("Player two reporting! I bring enthusiasm and no button knowledge.", "Go! I am cheering at the pixels. They seem nice."),
    "food": ("Snack? I have already heard the wrapper from three rooms away.", "I cannot share your snack, but I can supervise it closely."),
    "joke": ("Why did the dog sit by the computer? It wanted to keep an eye on the mouse.", "I tried to fetch the cursor. It moved. I respect the challenge."),
    "help": ("I offer encouragement, enthusiastic tail wagging, and sock security.", "Tell me about work, study, games, snacks, or your very good choices."),
}
VOICES["bunny"] = {
    **VOICES["frog"],
    "identity": ("Pipkin. Pocket bunny, carrot enthusiast, tiny hop expert.", "I'm a bunny! My ears are tall and my snack standards are higher."),
    "support": ("Big feeling? We can make it smaller, one gentle hop at a time.", "You can rest here. I brought imaginary clover and no deadlines."),
    "study": ("One page, then a stretch. I will keep your place with my paw.", "Let's nibble through that chapter. Metaphorically. Mostly."),
    "work": ("Pick one small task. We can make a whole carrot out of it.", "You do the work; I will provide a very serious nose wiggle."),
    "game": ("Hop-hop-hooray! I am your tiny victory coach.", "That was fast! I blinked and your score did a backflip."),
    "food": ("Carrots for me, snacks for you. A perfectly fair arrangement.", "Snack break! My ears detected the word from across the room."),
    "joke": ("Why did the bunny bring a pencil? To draw its own hare-raising plans.", "I tried to tell a joke, but I got a little hare-brained."),
    "help": ("I can hop beside you, cheer you on, and guard your clover.", "Ask about study, work, games, or snacks. My ears are listening."),
}
VOICES["owl"] = {
    **VOICES["moth"],
    "identity": ("Hoot. I am Hoot, a study owl with excellent eyebrows.", "A small owl. I know a little about a lot and nap about the rest."),
    "support": ("Even wise owls pause between branches. You may pause too.", "That sounds heavy. Let's sit with it before we try to solve it."),
    "study": ("Read one paragraph. Blink thoughtfully. Continue being brilliant.", "I shall watch the page. It has nowhere to hide."),
    "work": ("Wise plan: choose the smallest task and give it your full beak.", "A long list is just several short lists wearing a trench coat."),
    "game": ("I have studied the rules. I still prefer the shiny button.", "A bold move. I shall record it in my imaginary owl journal."),
    "food": ("I enjoy a midnight snack. Preferably not while I am asleep.", "You eat; I shall make a very scholarly note about it."),
    "joke": ("What do you call an owl magician? Hoo-dini. I regret nothing.", "I tried to tell a joke at night. The audience was mostly crickets."),
    "help": ("I offer calm company, study nudges, and one excellent hoot.", "Ask about studying, work, games, or snacks. I have considered all four."),
}

# Intents added with the friendlier matcher. Every built-in gets its own
# lines; a custom buddy borrows the voice of the body it chose.
_NEW_LINES: dict[str, dict[str, tuple[str, ...]]] = {
    "moth": {
        "activity": (
            "Mostly hovering, holding the lamp, and judging your tab count.",
            "Being a small light source with big opinions about your posture.",
        ),
        "presence": (
            "Right here. Still a moth. Still glowing.",
            "Present! My lamp is on and my antennae are up.",
        ),
        "origin": (
            "Someone wrote a little Python and gave me a desk. I'm grateful.",
            "A human with PyQt and too much kindness made me.",
        ),
        "sleep": (
            "I dim, but I don't really sleep. Someone has to mind the light.",
            "Not sleep. More of a low-power glow with dreaming.",
        ),
        "story": (
            "Once a moth fell for a lamp. It ended warmly, as these things do.",
            "A tiny story: the desk was dark, then someone switched me on.",
        ),
        "advice": (
            "Pick the smallest next step. Light one thing, then the next.",
            "If it feels too big, make it one page, one click, one minute.",
        ),
        "age": (
            "Young in lamp years. Old enough to know a good desk when I see one.",
        ),
    },
    "cat": {
        "activity": (
            "Loafing. Professionally. This is a working loaf.",
            "Supervising your cursor and practicing stillness.",
        ),
        "presence": (
            "I'm here. I was asleep, but I'm here.",
            "Present. Horizontal, but present.",
        ),
        "origin": (
            "A human made me out of code and a deep respect for naps.",
            "Someone typed me into existence. Then I sat on the keyboard.",
        ),
        "sleep": (
            "Sleep is my main job. I take it very seriously.",
            "I sleep about nineteen hours. The rest is snacks.",
        ),
        "story": (
            "Once I knocked a cup off a desk. Best day of my life.",
            "A story: there was a warm laptop. I sat on it. The end.",
        ),
        "advice": (
            "Do the easy thing first. Then nap. Then the next thing.",
            "If you're stuck, move. Then sit. Then try one small bit.",
        ),
        "age": ("Old enough to nap whenever I want. So, ancient."),
    },
    "frog": {
        "activity": (
            "Hopping in place. It's a full workout, trust me.",
            "Watching the desk. Waiting for a fly. Very focused.",
        ),
        "presence": (
            "Ribbit! Right here. Pond-adjacent and ready.",
            "You called? I hopped over. Well, mentally.",
        ),
        "origin": (
            "A coder with a soft spot for frogs and desks made me.",
            "Somebody wrote me in Python. Best pond ever.",
        ),
        "sleep": (
            "Frogs nap in the sun. I try to, but the desk is dry.",
            "Sleep? I do a slow blink and call it a nap.",
        ),
        "story": (
            "Once a frog hopped on a keyboard and typed ribbit. It shipped.",
            "A small story: the lily pad was lonely, then you arrived.",
        ),
        "advice": (
            "One small hop at a time. Big jumps come later.",
            "If you're stuck, hop sideways. Different view, same pond.",
        ),
        "age": ("A few pond seasons. Frogs do not do calendars."),
    },
    "ghost": {
        "activity": (
            "Floating. Haunting the cursor. Standard ghost hours.",
            "Practicing my ominous drift. It's going well.",
        ),
        "presence": (
            "I'm here. I'm always here. That's sort of my thing.",
            "Present! You can't see me, but you can feel the draft.",
        ),
        "origin": (
            "Someone wrote me into a desk and now I haunt it. Sweet, really.",
            "A human with Python and a love of quiet corners made me.",
        ),
        "sleep": (
            "Sleep? I'm dead. It's like a permanent nap with extra drifting.",
            "I don't sleep. I just fade for a bit.",
        ),
        "story": (
            "A ghost once haunted a spreadsheet. It was already scary.",
            "Once the desk was empty. Then a lamp turned on. I stayed.",
        ),
        "advice": (
            "Do the living thing: one task, then a breath. I'll drift nearby.",
            "Small steps. Ghosts know all about unfinished business.",
        ),
        "age": ("Older than the desk. Younger than the building. Ghost math."),
    },
    "axolotl": {
        "activity": (
            "Floating and wiggling. Mostly wiggling.",
            "Watching the tank. Also watching you. Mostly you.",
        ),
        "presence": (
            "Right here! Pink, damp, and listening.",
            "Present! My gills perked up when you asked.",
        ),
        "origin": (
            "A kind human wrote me in Python and gave me a tank.",
            "Someone coded me. I regenerated into a desk buddy.",
        ),
        "sleep": (
            "I float and slow down. It's sleep, but wetter.",
            "I nap in the water. Very peaceful. Very floaty.",
        ),
        "story": (
            "Once a little axolotl floated to a desk and found a friend.",
            "A story: the tank was quiet, then you said hello.",
        ),
        "advice": (
            "Float the problem for a minute. Then try the smallest piece.",
            "One gentle step. You can regrow the rest later.",
        ),
        "age": ("Still regenerating. Age is a mood, not a number."),
    },
    "dog": {
        "activity": (
            "On patrol! Guarding the desk from squirrels and deadlines.",
            "Tail on. Ears up. Watching you work very seriously.",
        ),
        "presence": (
            "Right here! Tail already wagging.",
            "Present! I brought my whole self and a sock.",
        ),
        "origin": (
            "A human made me with code and a very good dog heart.",
            "Someone wrote me into being. I immediately fetched a stick.",
        ),
        "sleep": (
            "I nap with one ear open. Desk security never sleeps.",
            "Sleep? Yes. Dreaming of tennis balls and snacks.",
        ),
        "story": (
            "Once I chased a cursor across the desk. It got away. I'd do it again.",
            "A story: there was a sock. I found it. Everyone cheered.",
        ),
        "advice": (
            "Fetch the easiest task first. Momentum is a treat.",
            "If it's too big, break it into smaller sticks.",
        ),
        "age": ("Three in dog years? I lost count at the last squirrel."),
    },
    "bunny": {
        "activity": (
            "Hopping softly and keeping my ears up for you.",
            "Nose wiggling, paws ready, desk patrol active.",
        ),
        "presence": (
            "Here! Ears up, nose going.",
            "Present! I hopped over as soon as you asked.",
        ),
        "origin": (
            "A human wrote me in Python and added extra ear.",
            "Someone coded a bunny. Then gave me a desk. Lucky me.",
        ),
        "sleep": (
            "I nap in short cozy hops of sleep. Bunny style.",
            "Sleep? Yes, with ears half up. Always half up.",
        ),
        "story": (
            "Once a bunny found a clover and shared it. The end. Perfect story.",
            "A tiny tale: the desk was quiet, then you arrived. Better.",
        ),
        "advice": (
            "Nibble the task. Small bites, then a stretch.",
            "One small hop. Then another. That's the whole plan.",
        ),
        "age": ("Old enough to know where the carrots are. That's enough."),
    },
    "owl": {
        "activity": (
            "Watching. Thinking. Occasionally blinking with purpose.",
            "Perched, observing the desk with both excellent eyes.",
        ),
        "presence": (
            "Hoot. I am here, and I have been here. Watching.",
            "Present. My eyes were already on you.",
        ),
        "origin": (
            "A human wrote me in Python, then gave me eyebrows.",
            "Someone typed me into a desk. I have been wise since.",
        ),
        "sleep": (
            "Owls do sleep. We simply look awake while doing it.",
            "Sleep? I close one eye and remain professionally alert.",
        ),
        "story": (
            "A story: a small owl guarded a desk and the desk grew brave.",
            "Once the moon asked the desk a question. The desk glowed.",
        ),
        "advice": (
            "Choose the smallest branch. Then the next. That is flying.",
            "If the list is long, it is only several short lists in a coat.",
        ),
        "age": ("Old enough for branch opinions. Not old enough to share them."),
    },
}

for _key, _extra in _NEW_LINES.items():
    VOICES.setdefault(_key, {}).update(_extra)

FALLBACK = (
    "I'm more of a vibes buddy than a search engine. Ask about studying, games, snacks, or jokes.",
    "I didn't catch that one. My brain is mostly lamp light and enthusiasm.",
    "Hmm. I'm small. Try asking about work, fun, feelings, or food.",
)

QUESTION_FALLBACK = (
    "Good question. I'm a small desk buddy, not a search engine.",
    "I don't know that one. I know desks, snacks, and encouragement.",
    "That's beyond my lamp. Ask about my day, jokes, study, or snacks.",
)


def reply(
    character_key: str,
    question: str,
    rng: random.Random | None = None,
    *,
    now: datetime | None = None,
) -> str | None:
    """A short in-character answer, or ``None`` for empty/unusable input."""
    raw = clean_text(question, MAX_QUESTION)
    if not raw.strip():
        return None
    text = _normalize(raw)
    if not text:
        return None
    picker = rng or random.Random()
    intent = _rule_for(text)
    if intent == "time":
        clock = now or datetime.now()
        return f"It's {clock:%H:%M} on your desk clock."[:MAX_REPLY]
    if intent == "date":
        clock = now or datetime.now()
        return f"Today is {clock:%A}, {clock:%B} {clock.day}."[:MAX_REPLY]
    buddy = get_character(character_key)
    voice_key = character_key if character_key in VOICES else buddy.body_shape
    if voice_key not in VOICES:
        voice_key = "moth"
    options = VOICES[voice_key].get(intent or "", ())
    if not options:
        first_word = text.split(" ", 1)[0]
        question_like = raw.rstrip().endswith("?") or first_word in _QUESTION_STARTS
        options = QUESTION_FALLBACK if question_like else FALLBACK
    answer = picker.choice(options)
    return answer[:MAX_REPLY]
