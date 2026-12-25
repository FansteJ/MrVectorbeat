import bisect
import math

# audio-osobine po kojima se porede pesme; redosled je i redosled osa u stablu
OSOBINE = ["danceability", "energy", "loudness", "speechiness", "acousticness",
           "instrumentalness", "liveness", "valence", "tempo"]


def normalizuj(df):
    """Z-skor svake osobine: (x - prosek) / standardna devijacija.
    Vraca niz pesme x osobine, istim redom kao u tabeli."""
    x = df[OSOBINE].to_numpy(dtype=float)
    return (x - x.mean(axis=0)) / x.std(axis=0)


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


def linearna_pretraga(tacke, porodice, izabrana, k):
    """Poredi izabranu pesmu (redni broj) sa svim pesmama.
    Vraca (lista k najblizih, broj izracunatih rastojanja)."""
    najblize = KNajblizih(k, porodice, porodice[izabrana])
    upit = tacke[izabrana]
    for i, tacka in enumerate(tacke):
        najblize.dodaj(math.dist(upit, tacka), i)
    return najblize.lista, len(tacke)
