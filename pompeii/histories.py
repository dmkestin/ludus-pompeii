"""Private backgrounds at entry. No simulation draws or model calls here."""
import json
from pathlib import Path
import random

ORIGINAL = "Original Twelve"
GENERATED = "Generated Twelve"
BLANK = "Blank Slate"
POPULATIONS = (ORIGINAL, GENERATED, BLANK)

# These are school names. Fighting classes stay in their original roster slots.
NAMES = "Felix Dama Maro Rufus Afer Varro Celer Strabo Titus Syros Gallus Victor".split()
SCHOOL_NAMES = (
    "Primus Secundus Hermes Faustus Crispus Niger Quintus Silvanus Sabinus "
    "Eutychus Fortunatus Maximus Flaccus Lucanus Vitalis Castor Scaeva Tertius "
    "Attalus Eutyches Firmus Albanus "
    "Auctus Onesimus Musaeus Antigonus Diomedes Andronicus Nicanor Amandus"
).split()

# Birthplace, languages and journey to Campania belong together. Other
# details are independent. All former occupations take place in Campania.
ORIGINS = (
    ("Capua, Campania", "Latin", "You grew up near the road leading out of Capua toward the river."),
    ("Pompeii, Campania", "Latin", "As a child you could hear the carts setting out for Nola from the gate."),
    ("Neapolis, Campania", "Greek and Latin", "You grew up in Neapolis. Greek was spoken in your household."),
    ("Nuceria, Campania", "Latin", "Your childhood home stood beside a track through the vineyards near Nuceria."),
    ("Puteoli, Campania", "Latin", "From your childhood home you could see ships arriving at Puteoli."),
    ("Near Beneventum, Italia", "Latin", "You came west from the hills near Beneventum while still a child."),
    ("Near Venusia, Italia", "Latin", "You spent your early years near Venusia before traveling west to Campania."),
    ("Syracusae, Sicilia", "Greek and Latin", "You came to Campania by sea from Sicily. You spoke Greek at home."),
    ("Utica, Africa Proconsularis", "Punic and Latin", "You heard Punic at home. You crossed from Africa to Italy before you were grown."),
    ("Massilia, Gallia Narbonensis", "Greek and Latin", "Your family spoke Greek in Massilia. You reached Campania on a coastal vessel."),
    ("Seleucia Pieria, Syria", "Greek and conversational Latin", "You came from the port of Seleucia as a child. You learned Latin after landing in Italy."),
)
TRADES = (
    ("Potter's assistant", "You worked clay in a trough and stacked unfired cups on boards to dry."),
    ("Vineyard worker", "You tied vines to stakes. At harvest you emptied baskets into a pressing tank."),
    ("Bakery worker", "You led a donkey around the mill and swept the oven floor before the loaves went in."),
    ("Carpenter's assistant", "You cut pegs for doors and held shutters in place while the hinges were fitted."),
    ("Stable attendant", "You fed mules and rubbed oil into the leather straps that held their packs."),
    ("Harbor laborer", "You unloaded sacks at Puteoli and carried them from the quay to the grain stores."),
    ("Shepherd", "You spent weeks in the hills with the flock and came down to the estate for shearing."),
    ("Fuller's assistant", "You worked cloth underfoot in a washing vat and spread garments to dry."),
    ("Smith's assistant", "You tended the charcoal fire and worked the bellows while the smith shaped iron fittings."),
    ("Farm laborer", "You cleared stones from fields and helped repair the channels carrying water to the crops."),
    ("Rope maker", "You twisted hemp into strands and walked the length of the yard laying them into rope."),
    ("Stone worker", "You carried blocks from the quarry face and drove wedges into cuts in the stone."),
    ("Fish seller's assistant", "You packed fish in salt and washed out the jars used to carry them to market."),
    ("Plasterer's assistant", "You sifted sand and mixed plaster in small batches before each section of wall was covered."),
    ("Basket maker", "You soaked willow rods and wove baskets for carrying grapes from the fields."),
)
FAMILY = (
    "Your mother worked in a kitchen. You remember her grinding spices on a flat stone.",
    "You grew up with an older brother. You last saw him during the olive harvest.",
    "Your younger sister lived near Neapolis when you last had news of her.",
    "Your earliest memories are of your grandmother spinning wool by a doorway.",
    "You shared a room with two cousins as a child.",
    "Your father tended animals. He showed you how to mend a broken strap.",
    "An aunt looked after you for much of your childhood.",
    "Your mother and her sister worked in the same household when you were young.",
    "You last saw your brother when he left for Rome with a merchant.",
    "You grew up in a household with several children. You never knew your father.",
    "Your sister has a young son. You saw him for the first time last winter.",
    "Your father made sandals. You used the scraps of leather for tying bundles.",
)
ARRIVALS = {
    "Enslaved": (
        "Your owner sold you to Lucius at the beginning of spring.",
        "After the death of your owner, his heirs sold you to a dealer who brought you to the school.",
        "You were among several workers sold when your owner divided his property. Lucius purchased you.",
    ),
    "Freeborn volunteer": (
        "You took an advance from Lucius and entered a contract to fight in the arena.",
        "After a winter of irregular work, you signed on for a term of gladiatorial service.",
    ),
    "Freedman and volunteer": (
        "Your former owner freed you last year. You have since contracted to fight for Lucius.",
        "You continued in the same trade after gaining your freedom. This spring you entered gladiatorial service for pay.",
    ),
}


def roster(population, roster_seed):
    """Return independent (name, history) pairs ready to freeze in a save."""
    if population == BLANK:
        return [(name, None) for name in NAMES]
    if population == ORIGINAL:
        originals = json.loads(Path(__file__).with_name("originals.json").read_text(encoding="utf8"))
        return [(name, originals[name]) for name in NAMES]
    if population != GENERATED or type(roster_seed) is not int or not 0 <= roster_seed < 10_000_000:
        raise ValueError("Choose a population and a roster number from 0 to 9999999.")

    rng = random.Random(roster_seed)
    # Keep the same 8 / 3 / 1 mix as the approved cast, without assigning traits.
    statuses = ["Enslaved"] * 8 + ["Freeborn volunteer"] * 3 + ["Freedman and volunteer"]
    rng.shuffle(statuses)
    size = len(NAMES)
    result = []
    for name, status, trade, family in zip(rng.sample(SCHOOL_NAMES, size), statuses,
                                           rng.sample(TRADES, size), rng.sample(FAMILY, size)):
        birthplace, languages, childhood = rng.choice(ORIGINS)
        occupation, work = trade
        age = rng.randint(21 if status.startswith("Freedman") else 19, 36)
        literacy = rng.choice(("None", "None", "Recognizes numbers", "Can read short messages in Latin"))
        story = f"{childhood} {family}\n\n{work}\n\n{rng.choice(ARRIVALS[status])}"
        result.append((name, dict(age=age, birthplace=birthplace, status=status, occupation=occupation,
                                  languages=languages, literacy=literacy, story=story)))
    return result
