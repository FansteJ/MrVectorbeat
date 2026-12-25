# audio-osobine po kojima se porede pesme; redosled je i redosled osa u stablu
OSOBINE = ["danceability", "energy", "loudness", "speechiness", "acousticness",
           "instrumentalness", "liveness", "valence", "tempo"]


def normalizuj(df):
    """Z-skor svake osobine: (x - prosek) / standardna devijacija.
    Vraca niz pesme x osobine, istim redom kao u tabeli."""
    x = df[OSOBINE].to_numpy(dtype=float)
    return (x - x.mean(axis=0)) / x.std(axis=0)
