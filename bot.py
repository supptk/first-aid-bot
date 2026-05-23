import os
import json
import time
import logging
from collections import defaultdict

from deep_translator import GoogleTranslator

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ["BOT_TOKEN"]
CACHE_FILE = "translations_cache.json"

# ─────────────────────────────────────────────────────────────────────────────
# English source strings  (single source of truth)
# ─────────────────────────────────────────────────────────────────────────────
T_EN = {
    "select_language": "Choose a language:",
    "main_menu": "What is the emergency? Select an option:",
    "injured": "Person was injured",
    "not_well": "Person is not feeling well",
    "know_first_aid": "I KNOW FIRST AID",
    "go_back": "Go Back",
    "change_language": "Change Language",
    "resolved": "Resolved",
    "persisting": "Persisting",
    "follow_up": "Is the problem resolved or still persisting?",
    "too_soon": "If the condition is severe or worsening, call emergency services now.",
    "thanks": "Thank you for using this bot. Please share it with your friends and family.",
    "helpline_title": "Emergency and Helpline Numbers:",
    "general_helpline": "India Emergency: 112 | Fire: 101 | Ambulance: 102 / 108",
    "animal_helpline": "Animal Emergency: Contact local animal rescue or veterinary emergency services.",
    "mental_helpline": "Mental Health Crisis: Tele-MANAS 14416",
    "caution": "This bot gives basic first-aid guidance only. It does not replace a doctor or emergency services.",
    "injured_menu": "What type of injury occurred?",
    "notwell_menu": "What symptoms are they experiencing?",
    "bleeding_kind": "What type of bleeding?",
    "limb_questions": "What type of limb injury?",
    "head_questions": "What is the severity of the head injury?",
    "burns_questions": "Is it a minor burn or a severe burn?",
    "electric_questions": "What is the person's condition after the electric shock?",
    "animal_questions": "What type of bite or scratch?",
    "drowning_questions": "Is the person breathing normally?",
    "car_questions": "What is the person's current condition?",
    "crush_questions": "Is the object still trapped?",
    "fainting_questions": "Did they faint and recover, or are they still unconscious?",
    "chest_questions": "What is the severity of the chest pain?",
    "seizure_questions": "Is the seizure ongoing or has it stopped?",
    "breath_questions": "How severe is the breathlessness?",
    "choking_menu": "Is the person able to cough?",
    "nose_bleed": "Nose bleed",
    "menstrual_bleed": "Menstrual bleeding",
    "cut_bleed": "Bleeding from a cut",
    "severe_bleed": "SEVERE BLEEDING",
    "snake_bite": "Snake bite",
    "dog_bite": "Dog bite",
    "cat_scratch": "Cat scratch",
    "insect_bite": "Insect sting or bite",
    "limb_fracture": "Possible fracture",
    "limb_sprain": "Possible sprain",
    "limb_severe": "Severe swelling or deformity",
    "head_mild": "Mild bump",
    "head_serious": "Confusion or vomiting",
    "head_unconscious": "Loss of consciousness",
    "burn_minor": "Minor burn",
    "burn_severe": "Severe burn",
    "elec_awake": "Person is awake",
    "elec_unconscious": "Person is unconscious",
    "drown_breathing": "Breathing normally",
    "drown_notbreathing": "Not breathing normally",
    "car_awake": "Awake and responsive",
    "car_severe": "Unconscious or severe bleeding",
    "crush_trapped": "Object still trapped",
    "crush_removed": "Object has been removed",
    "faint_recovered": "Recovered quickly",
    "faint_unconscious": "Still unconscious",
    "chest_mild": "Mild discomfort",
    "chest_severe": "Severe, pressure, or sweating",
    "seizure_stopped": "Seizure has stopped",
    "seizure_ongoing": "Seizure is ongoing",
    "breath_mild": "Mild breathlessness",
    "breath_severe": "Severe breathing trouble",
    "choking_mild": "Can cough",
    "choking_severe": "Cannot cough, speak, or breathe",
    "resolved_advice": "Great. Keep monitoring the person and seek medical help if symptoms return.",
    "persisting_advice": "Since it is still persisting, call emergency services or go to the nearest hospital now.",
    "unknown_msg": "I'm sorry but I didn't understand you. Please click one of the command buttons and continue.",
    "adv_nose": (
        "NOSEBLEED:\n"
        "Sit upright and lean slightly forward. Pinch the soft part of the nose just below the bone for "
        "10 minutes without releasing. Breathe through your mouth. Do NOT tilt the head back. "
        "If bleeding continues after 20 minutes, seek medical help."
    ),
    "adv_menstrual": (
        "MENSTRUAL BLEEDING:\n"
        "Use a clean pad or cloth and rest. If bleeding is unusually heavy (soaking more than one pad "
        "per hour), accompanied by severe pain, or you feel faint, seek medical help promptly."
    ),
    "adv_cut": (
        "CUT OR SCRAPE:\n"
        "Wash the cut under clean running water for several minutes. Apply firm direct pressure with a "
        "clean cloth for 3 to 15 minutes until bleeding stops. Cover with a sterile bandage. Seek medical "
        "help if the cut is deep, wide, or will not stop bleeding."
    ),
    "adv_severe_bleed": (
        "SEVERE BLEEDING:\n"
        "Apply firm, continuous direct pressure with a clean cloth. Do NOT remove soaked cloths, add more "
        "layers on top. Elevate the injured area above heart level if possible. Do NOT use a tourniquet "
        "unless trained. Call 112 immediately."
    ),
    "adv_limb": (
        "LIMB INJURY:\n"
        "Do NOT try to straighten or realign the limb. Keep it completely still and supported. Apply a cold "
        "pack wrapped in cloth for up to 20 minutes to reduce swelling. Do not give food or water in case "
        "surgery is needed. Seek medical help."
    ),
    "adv_head": (
        "HEAD INJURY:\n"
        "Keep the person still and calm. Do NOT move them if a neck or spine injury is possible. If they "
        "vomit, gently turn them on their side. Watch for: loss of consciousness, confusion, unequal pupils, "
        "repeated vomiting, or worsening headache. Call emergency help immediately if any of these occur."
    ),
    "adv_burns_minor": (
        "MINOR BURN:\n"
        "Immediately cool under cold (not ice-cold) running water for at least 20 minutes. Remove rings, "
        "watches, or tight clothing near the burn. Do NOT apply butter, toothpaste, or ice. Cover loosely "
        "with a sterile bandage. Seek medical help if larger than a palm or on face, hands, or joints."
    ),
    "adv_burns_severe": (
        "SEVERE BURN:\n"
        "Do NOT remove clothing stuck to the burn. Do NOT apply any creams or ice. Cover loosely with a "
        "clean, non-fluffy material. Keep the person warm to prevent shock. Call 112 immediately. "
        "Do not give food or water."
    ),
    "adv_electric": (
        "ELECTRIC SHOCK:\n"
        "Do NOT touch the person until you are certain the power is off. Turn off the power supply at the "
        "source. Call 112 immediately. Check for breathing and begin CPR if trained and the person is not "
        "breathing. Treat any visible burns."
    ),
    "adv_snake": (
        "SNAKE BITE:\n"
        "Keep the person completely still and calm to slow venom spread. Immobilize the bitten limb at or "
        "below heart level. Remove tight clothing or jewellery near the bite. Do NOT cut the wound, suck "
        "the venom, or apply a tourniquet. Call emergency services immediately."
    ),
    "adv_dog": (
        "DOG BITE:\n"
        "Wash the wound thoroughly with soap and clean water for at least 5 minutes. Apply gentle pressure "
        "if bleeding. Cover with a sterile bandage. Seek medical attention as soon as possible. A doctor "
        "will assess for rabies risk and may recommend a vaccine."
    ),
    "adv_cat": (
        "CAT SCRATCH OR BITE:\n"
        "Wash the area with soap and water. Cat bites can cause serious infection quickly. Watch for "
        "redness, swelling, warmth, or fever. Get medical advice if the skin is broken, especially "
        "if bitten and not just scratched."
    ),
    "adv_insect": (
        "INSECT STING OR BITE:\n"
        "If a stinger is visible, gently scrape it away with a fingernail. Do not squeeze or use tweezers. "
        "Wash the area and apply a cold pack. Watch for signs of severe allergic reaction: difficulty "
        "breathing, widespread hives, swelling of throat or face, dizziness. Call 112 immediately "
        "if any of these occur."
    ),
    "adv_drown": (
        "DROWNING OR NEAR-DROWNING:\n"
        "If the person is not breathing normally, begin CPR immediately if you are trained. Call 112. "
        "Even if they recover, all near-drowning victims should be assessed at a hospital as complications "
        "can develop hours later."
    ),
    "adv_car": (
        "HIT BY CAR:\n"
        "Do NOT move the person unless they are in immediate danger. Check responsiveness and breathing. "
        "Control any visible bleeding with firm pressure. Suspect spinal injury and keep the head and neck "
        "still. Call 112 immediately."
    ),
    "adv_crush": (
        "CRUSH INJURY:\n"
        "Do NOT remove a large trapped object as sudden release can cause shock. Call 112 immediately. "
        "Keep the person calm and still. Control any visible bleeding with gentle pressure. Keep them warm."
    ),
    "adv_faint": (
        "FAINTING:\n"
        "Lay the person flat on their back and raise their legs 20 to 30 cm if safe to do so. Loosen tight "
        "clothing. Ensure fresh air. If they do not regain consciousness within 1 to 2 minutes, place in "
        "the recovery position and call emergency help."
    ),
    "adv_chest": (
        "CHEST PAIN:\n"
        "Chest pain can be a heart attack. Treat as an emergency. Have the person sit or lie in a "
        "comfortable position. Loosen tight clothing. Do NOT give food or water. If they have prescribed "
        "nitroglycerin, help them take it. Call 112 immediately."
    ),
    "adv_seizure": (
        "SEIZURE:\n"
        "Protect the person from injury by clearing the area of hard objects. Do NOT restrain them or put "
        "anything in their mouth. Place something soft under their head. Time the seizure. After it stops, "
        "place them in the recovery position. Call 112 if the seizure lasts more than 5 minutes or they "
        "do not regain consciousness."
    ),
    "adv_stroke": (
        "STROKE:\n"
        "Use FAST: Face drooping, Arm weakness, Speech difficulty, Time to call 112. Do NOT give food or "
        "water. Keep the person calm and comfortable. Note the exact time symptoms started as this is "
        "critical for treatment. Call 112 immediately."
    ),
    "adv_vomit": (
        "VOMITING OR DIARRHEA:\n"
        "If the person is conscious, give small sips of water to prevent dehydration. Lay them on their "
        "side if vomiting to prevent choking. Seek immediate help if there is blood in vomit or stool, "
        "signs of severe dehydration, high fever, or severe abdominal pain."
    ),
    "adv_panic": (
        "PANIC ATTACK OR HYPERVENTILATION:\n"
        "Stay calm and speak reassuringly. Encourage the person to breathe slowly: inhale through the nose "
        "for 4 seconds, hold for 2, exhale through the mouth for 6. Stay with them. Panic attacks usually "
        "peak within 10 minutes. If symptoms worsen or they have chest pain, call for medical help."
    ),
    "adv_breath": (
        "BREATHLESSNESS:\n"
        "Help the person sit upright in a position they find easiest to breathe. Loosen tight clothing. "
        "Ensure fresh air. If they have an inhaler, assist them in using it. If breathlessness is severe, "
        "worsening, or accompanied by chest pain or bluish lips, call 112 immediately."
    ),
    "adv_headache": (
        "HEADACHE OR BLURRED VISION:\n"
        "Have the person rest in a quiet, dark room. Encourage hydration. A sudden severe headache, "
        "headache with fever and stiff neck, blurred vision, confusion, or weakness on one side can "
        "indicate a medical emergency. Call 112 immediately."
    ),
    "adv_suicide": (
        "MENTAL HEALTH CRISIS OR SUICIDAL THOUGHTS:\n"
        "This is urgent. Do NOT leave the person alone. Listen without judgment. Remove access to harmful "
        "objects if safe. Call Tele-MANAS: 14416 or national emergency: 112. Stay with them until "
        "professional help arrives."
    ),
    "adv_choking_mild": (
        "CHOKING (MILD - Can Cough):\n"
        "Encourage the person to keep coughing forcefully. Do NOT slap their back or perform abdominal "
        "thrusts while they can cough. Stay with them and monitor. If they stop coughing and cannot speak "
        "or breathe, treat as severe choking immediately."
    ),
    "adv_choking_severe": (
        "CHOKING (SEVERE - Cannot Cough, Speak, or Breathe):\n"
        "Stand behind them. Give up to 5 firm back blows between shoulder blades with the heel of your "
        "hand. If unsuccessful, give up to 5 abdominal thrusts: stand behind, wrap arms around waist, "
        "make a fist above navel, and thrust sharply inward and upward. Alternate 5 back blows and 5 "
        "abdominal thrusts. If they lose consciousness, call 112 and begin CPR."
    ),
}

# ─────────────────────────────────────────────────────────────────────────────
# Translation  (Google Translate via deep-translator, cached to disk)
# ─────────────────────────────────────────────────────────────────────────────
LANG_CODES = {
    "en": "en",
    "hi": "hi",
    "bn": "bn",
    "ta": "ta",
    "te": "te",
    "mr": "mr",
}

LANG_LABELS = {
    "en": "🇬🇧 English",
    "hi": "🇮🇳 हिंदी",
    "bn": "বাংলা",
    "ta": "தமிழ்",
    "te": "తెలుగు",
    "mr": "मराठी",
}


def build_translations() -> dict:
    """Load from cache or translate all strings via Google Translate."""
    if os.path.exists(CACHE_FILE):
        logger.info("Loading translations from cache.")
        with open(CACHE_FILE, encoding="utf-8") as f:
            cached = json.load(f)
        # Validate cache has all current keys for all languages
        all_keys = set(T_EN.keys())
        cache_ok = all(
            set(cached.get(lc, {}).keys()) >= all_keys
            for lc in LANG_CODES
        )
        if cache_ok:
            return cached

    logger.info("Translating strings via Google Translate (this runs once)...")
    result: dict = {"en": dict(T_EN)}

    for lang_code, gt_code in LANG_CODES.items():
        if lang_code == "en":
            continue
        result[lang_code] = {}
        translator = GoogleTranslator(source="en", target=gt_code)
        for key, value in T_EN.items():
            try:
                translated = translator.translate(value)
                result[lang_code][key] = translated if translated else value
            except Exception as e:
                logger.warning("Translation failed for key=%s lang=%s: %s", key, lang_code, e)
                result[lang_code][key] = value
            time.sleep(0.05)
        logger.info("Translated to %s", lang_code)

    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    logger.info("Translations cached to %s", CACHE_FILE)
    return result


T: dict = {}   # populated in main()

# ─────────────────────────────────────────────────────────────────────────────
# State management
# ─────────────────────────────────────────────────────────────────────────────
def _default_state():
    return {"lang": "en", "path": [], "current_menu": "lang_select"}


state_map: dict = defaultdict(_default_state)


def get_lang(chat_id):
    return state_map[chat_id]["lang"]


def set_lang(chat_id, lang):
    state_map[chat_id]["lang"] = lang


def get_menu(chat_id):
    return state_map[chat_id]["current_menu"]


def set_menu(chat_id, menu):
    state_map[chat_id]["current_menu"] = menu


def push_path(chat_id, step):
    state_map[chat_id]["path"].append(step)


def pop_path(chat_id):
    if state_map[chat_id]["path"]:
        return state_map[chat_id]["path"].pop()
    return None


def clear_path(chat_id):
    state_map[chat_id]["path"] = []


def kbtn(text, data):
    return InlineKeyboardButton(text, callback_data=data)


# ─────────────────────────────────────────────────────────────────────────────
# Keyboard builders
# ─────────────────────────────────────────────────────────────────────────────
def language_keyboard():
    return InlineKeyboardMarkup([
        [kbtn(LANG_LABELS["en"], "lang_en"), kbtn(LANG_LABELS["hi"], "lang_hi")],
        [kbtn(LANG_LABELS["bn"], "lang_bn"), kbtn(LANG_LABELS["ta"], "lang_ta")],
        [kbtn(LANG_LABELS["te"], "lang_te"), kbtn(LANG_LABELS["mr"], "lang_mr")],
    ])


def main_keyboard(lang):
    return InlineKeyboardMarkup([
        [kbtn("🩹 " + T[lang]["injured"], "menu_injured")],
        [kbtn("🤒 " + T[lang]["not_well"], "menu_notwell")],
        [kbtn("✅ " + T[lang]["know_first_aid"], "menu_know")],
        [kbtn("🌐 " + T[lang]["change_language"], "change_language")],
    ])


def injured_keyboard(lang):
    return InlineKeyboardMarkup([
        [kbtn("🩸 " + T[lang]["nose_bleed"][:6] + "…/Bleeding", "inj_bleeding")],
        [kbtn("🦴 Limb injury", "inj_limb"), kbtn("🧠 Head injury", "inj_head")],
        [kbtn("🔥 Burns", "inj_burns"), kbtn("⚡ Electric shock", "inj_electric")],
        [kbtn("🐾 Animal bite", "inj_animal"), kbtn("💧 Drowning", "inj_drown")],
        [kbtn("🚗 Hit by car", "inj_car"), kbtn("⚠️ Crush injury", "inj_crush")],
        [kbtn("😮 Choking", "inj_choking")],
        [kbtn("⬅️ " + T[lang]["go_back"], "go_back")],
    ])


def notwell_keyboard(lang):
    return InlineKeyboardMarkup([
        [kbtn("😵 Fainting", "not_faint")],
        [kbtn("❤️ Chest pain", "not_chest")],
        [kbtn("⚡ Seizures", "not_seizure")],
        [kbtn("🧠 Slurred speech / Stroke", "not_stroke")],
        [kbtn("🤢 Vomiting / Diarrhea", "not_vomit")],
        [kbtn("😰 Panic attack / Hyperventilation", "not_panic")],
        [kbtn("😮‍💨 Breathlessness", "not_breath")],
        [kbtn("🤕 Headache / Blurred vision", "not_headache")],
        [kbtn("💙 Suicidal thoughts / Depression", "not_suicide")],
        [kbtn("⬅️ " + T[lang]["go_back"], "go_back")],
    ])


def followup_keyboard(lang):
    return InlineKeyboardMarkup([
        [kbtn("✅ " + T[lang]["resolved"], "follow_resolved"),
         kbtn("⚠️ " + T[lang]["persisting"], "follow_persisting")],
        [kbtn("⬅️ " + T[lang]["go_back"], "go_back")],
    ])


def helpline_keyboard(lang):
    return InlineKeyboardMarkup([
        [kbtn("⬅️ " + T[lang]["go_back"], "go_back_to_menu")],
    ])


# ─────────────────────────────────────────────────────────────────────────────
# Send helpers  (always send NEW message, strip keyboard from previous)
# ─────────────────────────────────────────────────────────────────────────────
async def _dismiss_old_keyboard(query):
    """Remove buttons from the message the user just clicked."""
    try:
        await query.edit_message_reply_markup(reply_markup=None)
    except Exception:
        pass


async def _send(context: ContextTypes.DEFAULT_TYPE, chat_id: int, text: str,
                keyboard, parse_mode="Markdown"):
    await context.bot.send_message(
        chat_id=chat_id,
        text=text,
        reply_markup=keyboard,
        parse_mode=parse_mode,
    )


async def send_main_menu(context, chat_id, lang):
    set_menu(chat_id, "main")
    text = (
        f"*{T[lang]['main_menu']}*\n\n"
        f"_{T[lang]['caution']}_"
    )
    await _send(context, chat_id, text, main_keyboard(lang))


async def send_injured_menu(context, chat_id, lang):
    push_path(chat_id, "main")
    set_menu(chat_id, "injured")
    await _send(context, chat_id,
                f"🩹 *{T[lang]['injured_menu']}*",
                injured_keyboard(lang))


async def send_notwell_menu(context, chat_id, lang):
    push_path(chat_id, "main")
    set_menu(chat_id, "notwell")
    await _send(context, chat_id,
                f"🤒 *{T[lang]['notwell_menu']}*",
                notwell_keyboard(lang))


async def send_helpline(context, chat_id, lang, extra=""):
    set_menu(chat_id, "helpline")
    text = (
        f"{extra}\n\n"
        f"*{T[lang]['helpline_title']}*\n"
        f"🆘 {T[lang]['general_helpline']}\n"
        f"🐾 {T[lang]['animal_helpline']}\n"
        f"🧠 {T[lang]['mental_helpline']}\n\n"
        f"_{T[lang]['thanks']}_"
    )
    await _send(context, chat_id, text, helpline_keyboard(lang))


async def send_advice(context, chat_id, lang, advice_text, tag, parent_menu):
    push_path(chat_id, parent_menu)
    set_menu(chat_id, "advice_" + tag)
    text = (
        f"{advice_text}\n\n"
        f"───────────────\n"
        f"_{T[lang]['follow_up']}_"
    )
    await _send(context, chat_id, text, followup_keyboard(lang))


async def send_submenu(context, chat_id, lang, title_key, emoji, keyboard_fn,
                       menu_id, parent_menu):
    push_path(chat_id, parent_menu)
    set_menu(chat_id, menu_id)
    await _send(context, chat_id,
                f"{emoji} *{T[lang][title_key]}*",
                keyboard_fn(lang))


# ─────────────────────────────────────────────────────────────────────────────
# Sub-keyboards (for each sub-question step)
# ─────────────────────────────────────────────────────────────────────────────
def bleeding_keyboard(lang):
    return InlineKeyboardMarkup([
        [kbtn("🩸 " + T[lang]["nose_bleed"], "bleed_nose")],
        [kbtn("🩸 " + T[lang]["menstrual_bleed"], "bleed_menstrual")],
        [kbtn("🩹 " + T[lang]["cut_bleed"], "bleed_cut")],
        [kbtn("🚨 " + T[lang]["severe_bleed"], "bleed_severe")],
        [kbtn("⬅️ " + T[lang]["go_back"], "go_back")],
    ])


def limb_keyboard(lang):
    return InlineKeyboardMarkup([
        [kbtn("🦴 " + T[lang]["limb_fracture"], "limb_fracture")],
        [kbtn("🤕 " + T[lang]["limb_sprain"], "limb_sprain")],
        [kbtn("🚨 " + T[lang]["limb_severe"], "limb_severe")],
        [kbtn("⬅️ " + T[lang]["go_back"], "go_back")],
    ])


def head_keyboard(lang):
    return InlineKeyboardMarkup([
        [kbtn("😐 " + T[lang]["head_mild"], "head_mild")],
        [kbtn("😵 " + T[lang]["head_serious"], "head_serious")],
        [kbtn("🚨 " + T[lang]["head_unconscious"], "head_unconscious")],
        [kbtn("⬅️ " + T[lang]["go_back"], "go_back")],
    ])


def burns_keyboard(lang):
    return InlineKeyboardMarkup([
        [kbtn("🔥 " + T[lang]["burn_minor"], "burn_minor")],
        [kbtn("🚨 " + T[lang]["burn_severe"], "burn_severe")],
        [kbtn("⬅️ " + T[lang]["go_back"], "go_back")],
    ])


def electric_keyboard(lang):
    return InlineKeyboardMarkup([
        [kbtn("😐 " + T[lang]["elec_awake"], "elec_awake")],
        [kbtn("🚨 " + T[lang]["elec_unconscious"], "elec_unconscious")],
        [kbtn("⬅️ " + T[lang]["go_back"], "go_back")],
    ])


def animal_keyboard(lang):
    return InlineKeyboardMarkup([
        [kbtn("🐍 " + T[lang]["snake_bite"], "animal_snake")],
        [kbtn("🐕 " + T[lang]["dog_bite"], "animal_dog")],
        [kbtn("🐱 " + T[lang]["cat_scratch"], "animal_cat")],
        [kbtn("🐝 " + T[lang]["insect_bite"], "animal_insect")],
        [kbtn("⬅️ " + T[lang]["go_back"], "go_back")],
    ])


def drown_keyboard(lang):
    return InlineKeyboardMarkup([
        [kbtn("✅ " + T[lang]["drown_breathing"], "drown_breathing")],
        [kbtn("🚨 " + T[lang]["drown_notbreathing"], "drown_notbreathing")],
        [kbtn("⬅️ " + T[lang]["go_back"], "go_back")],
    ])


def car_keyboard(lang):
    return InlineKeyboardMarkup([
        [kbtn("😐 " + T[lang]["car_awake"], "car_awake")],
        [kbtn("🚨 " + T[lang]["car_severe"], "car_severe")],
        [kbtn("⬅️ " + T[lang]["go_back"], "go_back")],
    ])


def crush_keyboard(lang):
    return InlineKeyboardMarkup([
        [kbtn("⚠️ " + T[lang]["crush_trapped"], "crush_trapped")],
        [kbtn("✅ " + T[lang]["crush_removed"], "crush_removed")],
        [kbtn("⬅️ " + T[lang]["go_back"], "go_back")],
    ])


def choking_keyboard(lang):
    return InlineKeyboardMarkup([
        [kbtn("✅ " + T[lang]["choking_mild"], "choking_mild")],
        [kbtn("🚨 " + T[lang]["choking_severe"], "choking_severe")],
        [kbtn("⬅️ " + T[lang]["go_back"], "go_back")],
    ])


def faint_keyboard(lang):
    return InlineKeyboardMarkup([
        [kbtn("✅ " + T[lang]["faint_recovered"], "faint_recovered")],
        [kbtn("🚨 " + T[lang]["faint_unconscious"], "faint_unconscious")],
        [kbtn("⬅️ " + T[lang]["go_back"], "go_back")],
    ])


def chest_keyboard(lang):
    return InlineKeyboardMarkup([
        [kbtn("😐 " + T[lang]["chest_mild"], "chest_mild")],
        [kbtn("🚨 " + T[lang]["chest_severe"], "chest_severe")],
        [kbtn("⬅️ " + T[lang]["go_back"], "go_back")],
    ])


def seizure_keyboard(lang):
    return InlineKeyboardMarkup([
        [kbtn("✅ " + T[lang]["seizure_stopped"], "seizure_stopped")],
        [kbtn("🚨 " + T[lang]["seizure_ongoing"], "seizure_ongoing")],
        [kbtn("⬅️ " + T[lang]["go_back"], "go_back")],
    ])


def breath_keyboard(lang):
    return InlineKeyboardMarkup([
        [kbtn("😮 " + T[lang]["breath_mild"], "breath_mild")],
        [kbtn("🚨 " + T[lang]["breath_severe"], "breath_severe")],
        [kbtn("⬅️ " + T[lang]["go_back"], "go_back")],
    ])


# ─────────────────────────────────────────────────────────────────────────────
# Map: current_menu → (resend function and its args builder)
# ─────────────────────────────────────────────────────────────────────────────
async def resend_for_menu(context, chat_id, lang, menu):
    """Re-send the appropriate menu for the given menu id."""
    if menu in ("lang_select",):
        await _send(context, chat_id,
                    "👋 *Welcome to the First Aid Bot!*\n\nPlease select your language:",
                    language_keyboard())
    elif menu == "main":
        await send_main_menu(context, chat_id, lang)
    elif menu == "injured":
        await _send(context, chat_id,
                    f"🩹 *{T[lang]['injured_menu']}*", injured_keyboard(lang))
    elif menu == "notwell":
        await _send(context, chat_id,
                    f"🤒 *{T[lang]['notwell_menu']}*", notwell_keyboard(lang))
    elif menu == "bleeding":
        await _send(context, chat_id,
                    f"🩸 *{T[lang]['bleeding_kind']}*", bleeding_keyboard(lang))
    elif menu == "limb":
        await _send(context, chat_id,
                    f"🦴 *{T[lang]['limb_questions']}*", limb_keyboard(lang))
    elif menu == "head":
        await _send(context, chat_id,
                    f"🧠 *{T[lang]['head_questions']}*", head_keyboard(lang))
    elif menu == "burns":
        await _send(context, chat_id,
                    f"🔥 *{T[lang]['burns_questions']}*", burns_keyboard(lang))
    elif menu == "electric":
        await _send(context, chat_id,
                    f"⚡ *{T[lang]['electric_questions']}*", electric_keyboard(lang))
    elif menu == "animal":
        await _send(context, chat_id,
                    f"🐾 *{T[lang]['animal_questions']}*", animal_keyboard(lang))
    elif menu == "drown":
        await _send(context, chat_id,
                    f"💧 *{T[lang]['drowning_questions']}*", drown_keyboard(lang))
    elif menu == "car":
        await _send(context, chat_id,
                    f"🚗 *{T[lang]['car_questions']}*", car_keyboard(lang))
    elif menu == "crush":
        await _send(context, chat_id,
                    f"⚠️ *{T[lang]['crush_questions']}*", crush_keyboard(lang))
    elif menu == "choking":
        await _send(context, chat_id,
                    f"😮 *{T[lang]['choking_menu']}*", choking_keyboard(lang))
    elif menu == "faint":
        await _send(context, chat_id,
                    f"😵 *{T[lang]['fainting_questions']}*", faint_keyboard(lang))
    elif menu == "chest":
        await _send(context, chat_id,
                    f"❤️ *{T[lang]['chest_questions']}*", chest_keyboard(lang))
    elif menu == "seizure":
        await _send(context, chat_id,
                    f"⚡ *{T[lang]['seizure_questions']}*", seizure_keyboard(lang))
    elif menu == "breath":
        await _send(context, chat_id,
                    f"😮‍💨 *{T[lang]['breath_questions']}*", breath_keyboard(lang))
    elif menu == "helpline":
        await send_helpline(context, chat_id, lang)
    elif menu.startswith("advice_"):
        # Re-show follow-up keyboard only
        await _send(context, chat_id,
                    f"_{T[lang]['follow_up']}_", followup_keyboard(lang))
    else:
        await send_main_menu(context, chat_id, lang)


# ─────────────────────────────────────────────────────────────────────────────
# Handlers
# ─────────────────────────────────────────────────────────────────────────────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    clear_path(chat_id)
    set_menu(chat_id, "lang_select")
    welcome = (
        "👋 *Welcome to the First Aid Bot!*\n\n"
        "I provide step-by-step first aid guidance for injuries and emergencies.\n\n"
        "⚠️ _This bot gives basic guidance only and does not replace emergency services._\n\n"
        "Please select your language:"
    )
    await update.message.reply_text(welcome, reply_markup=language_keyboard(),
                                    parse_mode="Markdown")


async def unknown_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle any non-button input (text, voice, video, sticker, etc.)."""
    chat_id = update.effective_chat.id
    lang = get_lang(chat_id)
    menu = get_menu(chat_id)

    error_text = f"❌ _{T[lang]['unknown_msg']}_"
    await context.bot.send_message(chat_id, error_text, parse_mode="Markdown")
    await resend_for_menu(context, chat_id, lang, menu)


async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    chat_id = query.message.chat.id
    data = query.data
    lang = get_lang(chat_id)

    # Dismiss buttons on the message just pressed (preserve history as text)
    await _dismiss_old_keyboard(query)

    # ── Language selection ──────────────────────────────────────────────────
    if data.startswith("lang_"):
        lang = data.split("_", 1)[1]
        set_lang(chat_id, lang)
        clear_path(chat_id)
        await send_main_menu(context, chat_id, lang)
        return

    if data == "change_language":
        set_menu(chat_id, "lang_select")
        await _send(context, chat_id,
                    "🌐 *Please select your language:*",
                    language_keyboard())
        return

    # ── Go Back ─────────────────────────────────────────────────────────────
    if data == "go_back":
        prev = pop_path(chat_id)
        if prev == "main" or prev is None:
            await send_main_menu(context, chat_id, lang)
        elif prev == "injured":
            set_menu(chat_id, "injured")
            await _send(context, chat_id,
                        f"🩹 *{T[lang]['injured_menu']}*", injured_keyboard(lang))
        elif prev == "notwell":
            set_menu(chat_id, "notwell")
            await _send(context, chat_id,
                        f"🤒 *{T[lang]['notwell_menu']}*", notwell_keyboard(lang))
        else:
            await send_main_menu(context, chat_id, lang)
        return

    if data == "go_back_to_menu":
        clear_path(chat_id)
        await send_main_menu(context, chat_id, lang)
        return

    # ── Main menu ───────────────────────────────────────────────────────────
    if data == "menu_injured":
        await send_injured_menu(context, chat_id, lang)
        return

    if data == "menu_notwell":
        await send_notwell_menu(context, chat_id, lang)
        return

    if data == "menu_know":
        push_path(chat_id, "main")
        await send_helpline(context, chat_id, lang,
                            extra="📋 *Quick Reference and Emergency Numbers*")
        return

    # ── Injury sub-menus ────────────────────────────────────────────────────
    if data == "inj_bleeding":
        await send_submenu(context, chat_id, lang, "bleeding_kind", "🩸",
                           bleeding_keyboard, "bleeding", "injured")
        return
    if data == "inj_limb":
        await send_submenu(context, chat_id, lang, "limb_questions", "🦴",
                           limb_keyboard, "limb", "injured")
        return
    if data == "inj_head":
        await send_submenu(context, chat_id, lang, "head_questions", "🧠",
                           head_keyboard, "head", "injured")
        return
    if data == "inj_burns":
        await send_submenu(context, chat_id, lang, "burns_questions", "🔥",
                           burns_keyboard, "burns", "injured")
        return
    if data == "inj_electric":
        await send_submenu(context, chat_id, lang, "electric_questions", "⚡",
                           electric_keyboard, "electric", "injured")
        return
    if data == "inj_animal":
        await send_submenu(context, chat_id, lang, "animal_questions", "🐾",
                           animal_keyboard, "animal", "injured")
        return
    if data == "inj_drown":
        await send_submenu(context, chat_id, lang, "drowning_questions", "💧",
                           drown_keyboard, "drown", "injured")
        return
    if data == "inj_car":
        await send_submenu(context, chat_id, lang, "car_questions", "🚗",
                           car_keyboard, "car", "injured")
        return
    if data == "inj_crush":
        await send_submenu(context, chat_id, lang, "crush_questions", "⚠️",
                           crush_keyboard, "crush", "injured")
        return
    if data == "inj_choking":
        await send_submenu(context, chat_id, lang, "choking_menu", "😮",
                           choking_keyboard, "choking", "injured")
        return

    # ── Not-well sub-menus ──────────────────────────────────────────────────
    if data == "not_faint":
        await send_submenu(context, chat_id, lang, "fainting_questions", "😵",
                           faint_keyboard, "faint", "notwell")
        return
    if data == "not_chest":
        await send_submenu(context, chat_id, lang, "chest_questions", "❤️",
                           chest_keyboard, "chest", "notwell")
        return
    if data == "not_seizure":
        await send_submenu(context, chat_id, lang, "seizure_questions", "⚡",
                           seizure_keyboard, "seizure", "notwell")
        return
    if data == "not_breath":
        await send_submenu(context, chat_id, lang, "breath_questions", "😮‍💨",
                           breath_keyboard, "breath", "notwell")
        return
    if data == "not_stroke":
        await send_advice(context, chat_id, lang, T[lang]["adv_stroke"], "stroke", "notwell")
        return
    if data == "not_vomit":
        await send_advice(context, chat_id, lang, T[lang]["adv_vomit"], "vomit", "notwell")
        return
    if data == "not_panic":
        await send_advice(context, chat_id, lang, T[lang]["adv_panic"], "panic", "notwell")
        return
    if data == "not_headache":
        await send_advice(context, chat_id, lang, T[lang]["adv_headache"], "headache", "notwell")
        return
    if data == "not_suicide":
        await send_advice(context, chat_id, lang, T[lang]["adv_suicide"], "suicide", "notwell")
        return

    # ── Advice leaf nodes ───────────────────────────────────────────────────
    ADVICE_MAP = {
        "bleed_nose":     ("adv_nose",          "nose",        "bleeding"),
        "bleed_menstrual":("adv_menstrual",      "menstrual",   "bleeding"),
        "bleed_cut":      ("adv_cut",            "cut",         "bleeding"),
        "bleed_severe":   ("adv_severe_bleed",   "sev_bleed",   "bleeding"),
        "limb_fracture":  ("adv_limb",           "fracture",    "limb"),
        "limb_sprain":    ("adv_limb",           "sprain",      "limb"),
        "limb_severe":    ("adv_limb",           "limb_sev",    "limb"),
        "head_mild":      ("adv_head",           "head_mild",   "head"),
        "head_serious":   ("adv_head",           "head_ser",    "head"),
        "head_unconscious":("adv_head",          "head_unc",    "head"),
        "burn_minor":     ("adv_burns_minor",    "burn_min",    "burns"),
        "burn_severe":    ("adv_burns_severe",   "burn_sev",    "burns"),
        "elec_awake":     ("adv_electric",       "elec_aw",     "electric"),
        "elec_unconscious":("adv_electric",      "elec_unc",    "electric"),
        "animal_snake":   ("adv_snake",          "snake",       "animal"),
        "animal_dog":     ("adv_dog",            "dog",         "animal"),
        "animal_cat":     ("adv_cat",            "cat",         "animal"),
        "animal_insect":  ("adv_insect",         "insect",      "animal"),
        "drown_breathing":("adv_drown",          "drown_b",     "drown"),
        "drown_notbreathing":("adv_drown",       "drown_nb",    "drown"),
        "car_awake":      ("adv_car",            "car_aw",      "car"),
        "car_severe":     ("adv_car",            "car_sev",     "car"),
        "crush_trapped":  ("adv_crush",          "crush_tr",    "crush"),
        "crush_removed":  ("adv_crush",          "crush_rm",    "crush"),
        "faint_recovered":("adv_faint",          "faint_rec",   "faint"),
        "faint_unconscious":("adv_faint",        "faint_unc",   "faint"),
        "chest_mild":     ("adv_chest",          "chest_m",     "chest"),
        "chest_severe":   ("adv_chest",          "chest_s",     "chest"),
        "seizure_stopped":("adv_seizure",        "seiz_stop",   "seizure"),
        "seizure_ongoing":("adv_seizure",        "seiz_on",     "seizure"),
        "breath_mild":    ("adv_breath",         "breath_m",    "breath"),
        "breath_severe":  ("adv_breath",         "breath_s",    "breath"),
        "choking_mild":   ("adv_choking_mild",   "choke_m",     "choking"),
        "choking_severe": ("adv_choking_severe", "choke_s",     "choking"),
    }

    if data in ADVICE_MAP:
        adv_key, tag, parent = ADVICE_MAP[data]
        await send_advice(context, chat_id, lang, T[lang][adv_key], tag, parent)
        return

    # ── Follow-up ───────────────────────────────────────────────────────────
    if data == "follow_resolved":
        push_path(chat_id, get_menu(chat_id))
        await send_helpline(context, chat_id, lang,
                            extra=f"✅ *{T[lang]['resolved_advice']}*")
        return

    if data == "follow_persisting":
        push_path(chat_id, get_menu(chat_id))
        text = (
            f"🚨 *{T[lang]['persisting_advice']}*\n\n"
            f"_{T[lang]['too_soon']}_\n\n"
            f"*{T[lang]['helpline_title']}*\n"
            f"🆘 {T[lang]['general_helpline']}\n"
            f"🧠 {T[lang]['mental_helpline']}"
        )
        await _send(context, chat_id, text, helpline_keyboard(lang))
        set_menu(chat_id, "helpline")
        return

    # Fallback
    await send_main_menu(context, chat_id, lang)


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────
def main():
    global T
    T = build_translations()

    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(callback_handler))

    # Catch all non-command input: text, voice, video, sticker, document, photo
    app.add_handler(MessageHandler(
        filters.ALL & ~filters.COMMAND,
        unknown_message,
    ))

    logger.info("First Aid Bot is starting...")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
