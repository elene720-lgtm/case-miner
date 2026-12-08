"""Лист находок из описания карточек.

    python3 sheet.py cards.json out_dir/index.html

cards.json:
{
  "title": "Букинг: находки",                 # <title> и заголовок страницы
  "prefix": "bk",                             # префикс localStorage, уникальный для кейса
  "intro": "Я прошла страницу ... Всё, что написано под кадрами, видно в файлах, но ещё не подтверждено тобой.",
  "dictation": "дважды нажми Control",        # как включить диктовку у этого дизайнера; null — без абзаца
  "groups": [
    {"title": "Продукт и твоя роль", "lede": "Основа для блока фактов.",
     "cards": [
       {"id": "scope", "title": "Сервис бронирования", "see": "Что видно в файле",
        "ask": "Какая была твоя роль?", "imgs": [["final.jpg", "alt"]], "src": "https://figma.com/...",
        "ph": "Роль, команда, период"},
       {"id": "numbers", "title": "Цифры проекта", "quote": "«11 weeks, 24 screens»", "claim": true,
        "ask": "Откуда эти цифры?"}
     ]}
  ]
}
Картинки кладутся рядом с index.html и публикуются через files артефакта. Публиковать с capabilities {db: {}}:
отметки пишутся в коллекцию findings/<id> полями verdict (take|skip|diff) и note.
"""
import html, json, pathlib, sys

TPL = pathlib.Path(__file__).resolve().parent.parent / "assets" / "sheet_template.html"
MK = ('<div class="marks"><button type="button" class="mk take" data-v="take" aria-pressed="false">Верно, беру</button>'
      '<button type="button" class="mk skip" data-v="skip" aria-pressed="false">Не было / не нужно</button>'
      '<button type="button" class="mk diff" data-v="diff" aria-pressed="false">Было иначе</button></div>')


def card(c):
    e = html.escape
    s = f'    <article class="card{" claim" if c.get("claim") else ""}" data-id="{e(c["id"])}">\n'
    imgs = c.get("imgs") or []
    if len(imgs) == 1:
        s += f'      <img class="shot" src="{e(imgs[0][0])}" alt="{e(imgs[0][1])}">\n'
    elif imgs:
        s += '      <div class="shots">' + "".join(f'<img class="shot" src="{e(a)}" alt="{e(b)}">' for a, b in imgs) + '</div>\n'
    s += f'      <div class="body">\n        <h3>{c["title"]}</h3>\n'
    if c.get("quote"): s += f'        <blockquote>{c["quote"]}</blockquote>\n'
    if c.get("see"): s += f'        <p class="see"><span class="lbl">Что вижу в файле</span>{c["see"]}</p>\n'
    s += f'        <p class="ask"><span class="lbl">Вопрос</span>{c["ask"]}</p>\n'
    if c.get("src"): s += f'        <a class="src" href="{e(c["src"])}" target="_blank" rel="noopener">Открыть в Figma</a>\n'
    s += (f'        {MK}\n        <textarea class="note" id="n-{e(c["id"])}" rows="3" placeholder="{e(c.get("ph", "Ответ"))}" '
          f'aria-label="Ответ: {e(c["title"])}"></textarea>\n      </div>\n    </article>\n')
    return s


def build(spec):
    groups = spec["groups"]
    ids = [c["id"] for g in groups for c in g["cards"]]
    assert len(ids) == len(set(ids)), "id карточек повторяются"
    n = len(ids)
    has_claims = any(c.get("claim") for g in groups for c in g["cards"])
    body = f'<div class="wrap">\n  <h1>{spec["title"]}</h1>\n  <p class="intro">{spec["intro"]}</p>\n  <div class="how">\n'
    body += ('    <p><b>Как отвечать.</b> «Верно, беру», если находка правильная и пригодится. «Не было / не нужно», если такого не было '
             'или это мелочь. «Было иначе», если я поняла неправильно. В поле ответь на вопрос, пары слов хватит.</p>\n')
    if has_claims:
        body += ('    <p>Карточки с красной рамкой — утверждения из старого кейса. Цифры и исследования оттуда проверяем каждую: '
                 'если не помнишь, откуда она, отметь «Не было», и в кейс она не пойдёт.</p>\n')
    dict_line = f'Чтобы надиктовать ответ, поставь курсор в поле и {spec["dictation"]}. ' if spec.get("dictation") else ""
    body += f'    <p>{dict_line}Отметки сохраняются сами, можно прерываться.</p>\n  </div>\n'
    body += (f'  <div class="bar"><span id="count">Отмечено 0 из {n}</span><span class="meter"><i id="fill"></i></span>'
             f'<span class="status" id="status" role="status">Загрузка…</span>'
             f'<button type="button" id="copy" class="copy">Скопировать ответы</button></div>\n')
    for g in groups:
        body += (f'\n  <section class="grp">\n    <div><h2>{g["title"]}</h2><p class="lede">{g.get("lede", "")}</p></div>\n\n'
                 + "\n".join(card(c) for c in g["cards"]) + '  </section>\n')
    body += '</div>'
    t = TPL.read_text()
    return t.replace("{{TITLE}}", html.escape(spec["title"])).replace("{{PREFIX}}", spec["prefix"]).replace("{{BODY}}", body), n


if __name__ == "__main__":
    spec = json.loads(pathlib.Path(sys.argv[1]).read_text())
    out = pathlib.Path(sys.argv[2]); out.parent.mkdir(parents=True, exist_ok=True)
    page, n = build(spec); out.write_text(page)
    missing = [c["imgs"] for g in spec["groups"] for c in g["cards"] if c.get("imgs")]
    missing = [a for im in missing for a, _ in im if not (out.parent / a).exists()]
    print(f"{n} карточек → {out}" + (f"; нет картинок: {', '.join(missing)}" if missing else ""))
