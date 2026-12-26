import bisect
import math
import time

import numpy as np

# audio-osobine po kojima se porede pesme; redosled je i redosled osa u stablu
OSOBINE = ["danceability", "energy", "loudness", "speechiness", "acousticness",
           "instrumentalness", "liveness", "valence", "tempo"]


def normalizuj(df):
    """Z-skor svake osobine: (x - prosek) / standardna devijacija.
    Vraca niz pesme x osobine, istim redom kao u tabeli."""
    x = df[OSOBINE].to_numpy(dtype=float)
    return (x - x.mean(axis=0)) / x.std(axis=0)


def tipicno_rastojanje(tacke, broj_parova=200_000):
    """Medijana rastojanja izmedju dve nasumicno izabrane pesme."""
    rng = np.random.default_rng(42)     # isti parovi pri svakoj gradnji
    a, b = rng.integers(0, len(tacke), size=(2, broj_parova))
    return float(np.median(np.linalg.norm(tacke[a] - tacke[b], axis=1)))


def procenat_slicnosti(rastojanje, tipicno):
    """100 je isti zvuk, 0 znaci da pesma nije slicnija od nasumicno izabrane."""
    return max(0.0, 100 * (1 - rastojanje / tipicno))


class KNajblizih:
    """Lista od najvise k najblizih pesama do sada, po jedna iz svake porodice.
    Elementi su (rastojanje, redni broj pesme), od najblize; kad su rastojanja
    jednaka, prednost ima pesma sa manjim rednim brojem."""

    def __init__(self, k, porodice, izbaci):
        self.k = k
        self.porodice = porodice
        self.izbaci = izbaci        # porodica izabrane pesme
        self.lista = []

    def dodaj(self, rastojanje, i):
        nova = (rastojanje, i)
        if len(self.lista) == self.k and nova > self.lista[-1]:
            return
        porodica = self.porodice[i]
        if porodica == self.izbaci:
            return
        # od dve verzije iste pesme ostaje bliza
        for stara in self.lista:
            if self.porodice[stara[1]] == porodica:
                if stara < nova:
                    return
                self.lista.remove(stara)
                break
        bisect.insort(self.lista, nova)
        if len(self.lista) > self.k:
            self.lista.pop()

    def granica(self):
        """Rastojanje k-te pesme; dok lista nije puna, nema granice."""
        return self.lista[-1][0] if len(self.lista) == self.k else math.inf


def linearna_pretraga(tacke, porodice, izabrana, k):
    """Poredi izabranu pesmu (redni broj) sa svim pesmama.
    Vraca (lista k najblizih, broj izracunatih rastojanja)."""
    najblize = KNajblizih(k, porodice, porodice[izabrana])
    upit = tacke[izabrana]
    for i, tacka in enumerate(tacke):
        najblize.dodaj(math.dist(upit, tacka), i)
    return najblize.lista, len(tacke)


def napravi_stablo(tacke, indeksi=None, dubina=0):
    """Gradi k-d stablo rekurzivno, kao na vezbama. tacke: niz pesme x osobine,
    indeksi: redni brojevi pesama koje idu u ovo podstablo (na pocetku sve)."""
    if indeksi is None:
        indeksi = np.arange(len(tacke))
    if len(indeksi) == 0:
        return None

    osa = dubina % tacke.shape[1]       # ose se smenjuju po nivoima
    poredjani = indeksi[np.argsort(tacke[indeksi, osa], kind="stable")]
    sredina = len(poredjani) // 2       # medijana
    return {
        "indeks": int(poredjani[sredina]),
        "osa": osa,
        "levo": napravi_stablo(tacke, poredjani[:sredina], dubina + 1),
        "desno": napravi_stablo(tacke, poredjani[sredina + 1:], dubina + 1),
    }


def dubina_stabla(cvor):
    if cvor is None:
        return 0
    return 1 + max(dubina_stabla(cvor["levo"]), dubina_stabla(cvor["desno"]))


def pretraga_stablom(stablo, tacke, porodice, izabrana, k):
    """Isti rezultat kao linearna_pretraga, ali preskace grane u kojima ne moze
    biti blize pesme. Vraca (lista k najblizih, broj posecenih cvorova)."""
    najblize = KNajblizih(k, porodice, porodice[izabrana])
    upit = tacke[izabrana]
    poseceno = 0

    def obidji(cvor):
        nonlocal poseceno
        if cvor is None:
            return
        poseceno += 1
        i, osa = cvor["indeks"], cvor["osa"]
        najblize.dodaj(math.dist(upit, tacke[i]), i)

        # rastojanje do ravni podele, ne do pesme u cvoru
        razlika = upit[osa] - tacke[i][osa]
        if razlika < 0:
            blize, dalje = cvor["levo"], cvor["desno"]
        else:
            blize, dalje = cvor["desno"], cvor["levo"]
        obidji(blize)
        # <= zbog pesama na istom rastojanju kao k-ta
        if abs(razlika) <= najblize.granica():
            obidji(dalje)

    obidji(stablo)
    return najblize.lista, poseceno


def _izmeri(pretraga, ponavljanja=3):
    """Vraca (rezultat, najkrace vreme u ms); najkrace je najmanje poremeceno
    drugim programima na racunaru."""
    vremena = []
    for _ in range(ponavljanja):
        pocetak = time.perf_counter()
        rezultat = pretraga()
        vremena.append(1000 * (time.perf_counter() - pocetak))
    return rezultat, min(vremena)


def uporedi(model, izabrana, k):
    """Ista pretraga na oba nacina: vremena, broj izracunatih rastojanja i da li
    su rezultati isti."""
    tacke, porodice = model["tacke"], model["porodice"]
    (iz_stabla, poseceno), ms_stablo = _izmeri(
        lambda: pretraga_stablom(model["stablo"], tacke, porodice, izabrana, k))
    (linearno, ukupno), ms_linearno = _izmeri(
        lambda: linearna_pretraga(tacke, porodice, izabrana, k))
    return {"ms_stablo": ms_stablo, "ms_linearno": ms_linearno, "poseceno": poseceno,
            "ukupno": ukupno, "isto": iz_stabla == linearno}
