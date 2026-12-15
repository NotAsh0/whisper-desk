from time import perf_counter
import re
from statistics import median

from models import HOME
from engine import decode, load, transcribe

reference = """The library opens at nine in the morning. Please return the blue book before Friday.
After lunch we will take the train to the city and meet our friends at the station.
Remember to bring a bottle of water and a warm jacket."""


def words(text):
    return re.findall("[a-z]+", text.lower().replace("9", "nine"))


def errors(a, b):
    row = list(range(len(b) + 1))
    for i, word in enumerate(a, 1):
        prev, row = row, [i]
        for j, token in enumerate(b, 1):
            row.append(min(row[-1]+1, prev[j]+1, prev[j-1]+(word != token)))
    return row[-1]


if __name__ == "__main__":
    audio = decode(HOME / "sample.wav")
    for name in ["tiny", "base", "small"]:
        model = load(name, print)
        times = []
        for _ in range(3):
            start = perf_counter()
            result = transcribe(model, audio, lambda x: None)
            times.append(perf_counter()-start)
        text = " ".join(s["text"] for s in result["segments"])
        print(name, times, median(times), errors(words(reference), words(text)), len(words(reference)), text)
