"""Makes ../dual-screen-app/assets/firered/words.txt (Korean word, tab, English) from ko_en.txt and the game's names."""
import re, sys, collections
PART = set("이 가 을 를 은 는 의 에 에서 에게 에게서 에게는 에는 에도 에서는 에서도 에선 엔 로 으로 로는 으로는 로도 으로도 로부터 으로부터 과 와 랑 이랑 과의 와의 도 만 만이 만을 만은 만의 만으로 까지 까지의 부터 보다 보다는 보다도 처럼 같이 마다 이나 나 이라도 라도 이라면 라면 이라고 라고 이라는 라는 이라 라 이란 란 이다 다 이야 야 이지 지 이지만 지만 이고 고 이며 며 인 이네 네 이구나 구나 이군 군 이냐 냐 이니 니 이니까 니까 이죠 죠 이에요 예요 에요 입니다 입니까 인데 인가 일까 일 이면 이었다 이었어 였다 였어 들 들이 들은 들을 들의 들도 들에게 들과 이든 든 이든지 이여 여 아 밖에 뿐 뿐이다 뿐이야 조차 에만 에다 에서의 이랑은 하고 한테 한테서 께 께서 쯤 씩 정도 이잖아 잖아 인지 이라니 라니 이라서 라서 요 이요 이로 이로다".split())
def read(f):
    d = {}
    for l in open(f, encoding="utf-8"):
        if l.startswith('#'): continue
        for e in l.strip().split('|'):
            if '=' in e: k, v = e.split('=', 1); d[k] = v
    return d
def find(w, d):
    if w in d: return d[w]
    for n in range(len(w), 0, -1):
        if n == len(w) or w[n:] in PART:
            if w[:n] + '+' in d: return d[w[:n] + '+']
        if w[:n] + '-' in d: return d[w[:n] + '-']
L = [l.split('\t', 1) for l in open("../dual-screen-app/assets/firered/lines.txt", encoding="utf-8").read().split('\n') if '\t' in l]
count = collections.Counter(w for a, _ in L[1:] for w in re.findall('[가-힣]+', a)); d = read("ko_en.txt")
with open("../dual-screen-app/assets/firered/names.txt", encoding="utf-8") as stream:
    pairs = (line.rstrip("\n").split("\t", 1) for line in stream)
    names = {a: b.title() if b.isupper() else b for a, b in pairs
             if len(a) > 1 and re.fullmatch('[가-힣]+', a)}
out, by = {}, collections.defaultdict(list)
for w in count:
    v = d.get(w) or names.get(w)
    n = next((n for n in range(len(w) - 1, 1, -1) if w[:n] in names and w[n:] in PART), 0)
    s = next((k for k in range(len(w), 0, -1) if w[:k] + '-' in d or w[:k] + '+' in d and w[k:] in PART), 0)
    v = v or (names[w[:n]] if n and n >= s else find(w, d))
    if v: out[w] = v; by[s, w[:s]].append(w)
for w, v in names.items(): out.setdefault(w, d.get(w) or v)
if __name__ == "__main__":
    open("../dual-screen-app/assets/firered/words.txt", "w", encoding="utf-8", newline="\n").write(''.join(f"{k}\t{v}\n" for k, v in sorted(out.items())))
    miss = [(w, n) for w, n in count.most_common() if w not in out]
    print(sum(w in out for w in count), "of", len(count), "| running words", round(1 - sum(n for _, n in miss) / sum(count.values()), 4))
    if len(sys.argv) > 1: print(' '.join(sorted(w for w, _ in miss)))
