"""German words of the marking viewer. In the conditions T is a low (a high when the pattern breaks
downward) and H the other one; UNTER and UEBER likewise."""

NAMES = {
    "head_shoulders": "Schulter-Kopf-Schulter",
    "inverse_head_shoulders": "Umgekehrte Schulter-Kopf-Schulter",
    "double_top": "Doppeltop", "double_bottom": "Doppelboden",
    "triple_top": "Dreifachtop", "triple_bottom": "Dreifachboden",
    "ascending_triangle": "Aufsteigendes Dreieck", "descending_triangle": "Absteigendes Dreieck",
    "symmetrical_triangle": "Symmetrisches Dreieck", "falling_wedge": "Fallender Keil",
    "rising_wedge": "Steigender Keil", "channel_down": "Abwärtskanal",
    "channel_up": "Aufwärtskanal", "rectangle": "Rechteck (Seitwärtsspanne)",
    "flag": "Bullenflagge", "bear_flag": "Bärenflagge", "pennant": "Wimpel",
    "cup": "Tasse mit Henkel", "rounding_bottom": "Runder Boden (Untertasse)"}

STEPS = {"second low": "zweites T steht", "third low": "drittes T steht",
         "right shoulder": "rechte Schulter hat gedreht", "second trough": "Kopf steht, rechte "
         "Schulter fehlt noch", "handle": "Henkel bildet sich", "back near the rim":
         "zurück am Rand", "break": "Ausbruch"}

RULES = {
    "a bowl fits": "Eine Schüsselform passt auf die Kurse",
    "back near the rim": "Der Kurs ist zurück in der Nähe des Rands",
    "begins after the move into it": "Das Muster beginnt erst nach der Bewegung davor",
    "both lines touched early": "Beide Linien werden früh berührt",
    "both lines touched twice": "Jede Linie wird mindestens zweimal berührt",
    "both rallies between them": "Zwischen den drei Ts liegen zwei deutliche Gegenbewegungen",
    "both shoulders have a width": "Beide Schultern dauern mehr als eine Kerze",
    "bottom in the middle": "Der tiefste Bereich liegt in der Mitte",
    "bowl of 25 to 120 bars": "Schüssel aus 25 bis 120 Kerzen",
    "break before the tip": "Ausbruch vor der Spitze, aber nicht zu früh",
    "break comes in time": "Der Ausbruch kommt rechtzeitig",
    "channel slopes": "Der Kanal ist deutlich geneigt",
    "close beyond the line": "Schlusskurs klar jenseits der Linie",
    "closes stay inside": "Die Schlusskurse bleiben zwischen den Linien",
    "cup of 20 to 120 bars": "Tasse aus 20 bis 120 Kerzen",
    "drifts sideways or back": "Die Pause läuft seitwärts oder leicht zurück",
    "both rallies end on one level": "Die beiden Gegenbewegungen enden auf ähnlicher Höhe",
    "even spacing": "Die drei Ts haben ähnliche Abstände",
    "exactly three lows": "Genau drei Ts",
    "few shadows through the lines": "Kaum Dochte durch die Linien",
    "first close beyond": "Es ist der erste Schlusskurs jenseits der Linie",
    "flag narrow against the pole": "Die Pause ist schmal im Vergleich zum Mast",
    "gives back at most half": "Höchstens die Hälfte des Masts wird zurückgegeben",
    "handle has formed": "Der Henkel ist ausgebildet",
    "handle shallow": "Der Henkel ist flach",
    "handle shorter than the cup": "Der Henkel ist deutlich kürzer als die Tasse",
    "head beyond both shoulders": "Der Kopf liegt deutlich jenseits beider Schultern",
    "head is the lowest of all": "Der Kopf ist das äußerste T der ganzen Strecke",
    "head stands out": "Der Kopf ragt klar über die Schultern hinaus",
    "height against noise": "Größer als das übliche Rauschen dieser Münze",
    "highs fall and lows rise": "Hochs fallen, Tiefs steigen",
    "last low has held": "Das letzte T hat einige Kerzen gehalten",
    "left rim is a peak": "Der linke Rand ist ein echtes Hoch",
    "left shoulder is no mere shadow": "Die linke Schulter besteht nicht nur aus einem Docht",
    "left shoulder is a swing": "Die linke Schulter ist deutlich ausgeprägt",
    "lines converge": "Die Linien laufen zusammen",
    "lines level": "Die Linien sind waagrecht",
    "lines parallel": "Die Linien sind parallel",
    "long enough": "Lang genug",
    "lowest bar inside the bowl": "Die tiefste Kerze liegt innen, nicht am Rand",
    "lows far enough apart": "Die Ts liegen weit genug auseinander",
    "lows on one level": "Die Ts liegen auf einer Höhe",
    "lows rise": "Die schräge Linie ist deutlich geneigt",
    "middle low reaches the level": "Das mittlere T reicht an die Höhe der beiden anderen",
    "neck in the middle": "Das H liegt etwa in der Mitte",
    "neckline not steep": "Die Nackenlinie ist nicht steil",
    "no higher high skipped": "Kein stärkeres H ausgelassen",
    "no long stretch without a touch": "Keine lange Strecke ohne Berührung",
    "no lower low skipped": "Kein stärkeres T ausgelassen",
    "no shadow far beyond the lines": "Kein einzelner Docht weit durch das ganze Muster",
    "not a pennant": "Läuft nicht spitz zu (sonst wäre es ein Wimpel)",
    "not a single spike": "Das T ist kein einzelner Docht",
    "nothing above the rims": "Dazwischen nichts über den Rändern",
    "one head and no second": "Ein Kopf, kein zweiter",
    "orderly, between two lines": "Die Pause verläuft geordnet",
    "pause neither short nor long": "Die Pause ist weder zu kurz noch zu lang",
    "pole against noise": "Der Mast ist groß gegenüber dem Rauschen",
    "pole is a straight run": "Der Mast ist eine gerade Bewegung",
    "pole is no mere rebound": "Der Mast ist mehr als eine bloße Gegenbewegung",
    "pole is steep": "Der Mast ist steil",
    "pole of closes, not of a spike": "Der Mast besteht aus Schlusskursen, nicht aus einem Docht",
    "price stays under the neckline": "Vor dem Ausbruch kein Schlusskurs jenseits der Nackenlinie",
    "price swings from side to side": "Der Kurs pendelt zwischen den Linien",
    "prior move": "Davor gab es eine klare Bewegung in das Muster hinein",
    "right shoulder is a swing": "Die rechte Schulter ist deutlich ausgeprägt",
    "right shoulder takes its time": "Die rechte Schulter hat genug Zeit",
    "rims are no single spikes": "Die Ränder sind keine einzelnen Dochte",
    "rims on one level": "Beide Ränder liegen auf einer Höhe",
    "round, not a V": "Rund, kein V",
    "shoulders alike": "Die Schultern sind ähnlich groß",
    "starts at a new low": "Beginnt an einem neuen T",
    "the swings reach the lines": "Die meisten Schwünge erreichen eine Linie",
    "time symmetry": "Links und rechts dauern ähnlich lang",
    "touches in all": "Mindestens fünf Berührungen insgesamt",
    "two lows and no third": "Zwei Ts, kein drittes",
    "volume at the break": "Mehr Volumen als üblich beim Ausbruch",
    "volume dries up": "Das Volumen nimmt im Muster ab"}


def turned(text: str, side: int) -> str:
    """Fill in the words for a pattern that breaks upward (1) or downward (-1)."""
    low, high = ("Tief", "Hoch") if side > 0 else ("Hoch", "Tief")
    out = []
    for w in text.split(" "):
        core = w.rstrip(".,")
        tail = w[len(core):]
        out.append({"T": low, "Ts": low + "s", "H": high, "Hs": high + "s"}.get(core, core) + tail)
    return " ".join(out)


def step(text: str, side: int) -> str:
    if text.startswith("touch"):
        return f"{text.split()[1]} Berührungen"
    if text.startswith("pause"):
        return f"Pause seit {text.split()[2]} Kerzen" + (
            ", läuft spitz zu" if text.endswith("narrowing") else "")
    return turned(STEPS[text], side)


# --------------------------------------------------------------- what surrounds a pattern (round 2)
def number(v: float, places: int = 1) -> str:
    return f"{v:.{places}f}".replace(".", ",")


def around(r: dict) -> str:
    """The impulse, its volume, the trend and the volume in the pattern, in plain words."""
    q, out = r["impulse"], []
    way = {1: "aufwärts", -1: "abwärts", 0: "seitwärts"}
    if q is not None:
        bars = "einer Kerze" if q["bars"] == 1 else f"{q['bars']} Kerzen"
        size = "Starke" if r["strong"] else "Schwache"
        out.append(f"{size} Bewegung {way[q['way']]} vor dem Muster: {number(q['size'], 0)} "
                   f"übliche Kerzenlängen in {bars}, {number(q['per_height'])}-mal so groß wie das "
                   "Muster.")
        if q["volume"] == q["volume"]:
            who = "Käufer" if q["push"] * q["way"] > 0 else "Verkäufer"
            much = "deutlich" if abs(q["push"]) > 0.05 else "kaum"
            out.append(f"Volumen dabei {number(q['volume'])}-mal so hoch wie üblich, {who} {much} "
                       "in der Überzahl.")
        out.append(f"Davon hat das Muster bis zu {100 * min(q['retraced'], 9.99):.0f} % wieder "
                   "zurückgeholt.")
        dry = r.get("dries")
        if dry == dry and dry is not None:
            how = ("nimmt im Muster ab" if dry <= 0.8 else "nimmt im Muster zu" if dry >= 1.25
                   else "bleibt im Muster etwa gleich")
            out.append(f"Das Volumen {how}.")
        out.append(f"Trend davor: {way[r['before']['trend']]}.")
    out.append(f"Trend jetzt: {way[r['now']['trend']]}.")
    return " ".join(out)


def book(r: dict) -> str:
    """What the textbooks make of it."""
    side = {1: "nach oben", -1: "nach unten"}
    if r["class"] is None:
        return ""
    if r["expects"] == 0:
        return ("Lehrbuch: offen. Vor dem Muster liegt keine starke Bewegung, die es fortsetzen "
                "könnte.")
    name = {"continuation": "Fortsetzung", "reversal": "Umkehr", "trend": "Trendkanal",
            "undecided": "ohne starke Bewegung davor"}[r["class"]]
    return f"Lehrbuch: {name}. Erwartet wird die Bewegung {side[r['expects']]}."
