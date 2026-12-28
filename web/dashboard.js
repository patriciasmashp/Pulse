const $ = (id) => document.getElementById(id),
  D = JSON.parse($("snapshot").textContent),
  esc = (s) =>
    String(s)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;");
$("status").textContent = D.demo
  ? "Деморежим · вымышленные данные"
  : D.state + " · в базе за сутки " + D.recent;
if (D.running)
  setTimeout(() => {
    if (!Object.keys(drafts).length) location.reload();
  }, 15000);
for (let [k, arr] of [
  ["cat", D.cats],
  ["geo", D.places],
])
  for (let v of arr) $(k).add(new Option(v, v));
let rows = [],
  hours,
  drafts = {};
const pct = (r) => (r.prev ? (r.growth > 0 ? "+" : "") + r.growth + "%" : "—");
function graph(r, big = false) {
  let data = r.bins.slice().reverse(),
    m = Math.max(...data, 1),
    w = big ? 360 : 110,
    h = big ? 108 : 30;
  let points = data.map((n, i) => [
    (i * w) / (data.length - 1),
    h + 3 - (n * h) / m,
  ]);
  return (
    '<svg class="chartSVG" viewBox="-3 0 ' +
    (w + 6) +
    " " +
    (h + 8) +
    '">' +
    (big
      ? [3, 39, 75, 111]
          .map((y) => '<path stroke="#e8e9f1" d="M0 ' + y + 'h360"/>')
          .join("") +
        '<path stroke="#aca9be" stroke-dasharray="4 4" d="M180 0v110"/>'
      : "") +
    '<polygon fill="#eee9ff" points="0,' +
    (h + 3) +
    " " +
    points.join(" ") +
    " " +
    w +
    "," +
    (h + 3) +
    '"/><polyline fill="none" stroke="#7050df" stroke-width="2.6" stroke-linejoin="round" points="' +
    points.join(" ") +
    '"/>' +
    points
      .map(
        ([x, y], i) =>
          '<circle cx="' +
          x +
          '" cy="' +
          y +
          '" r="' +
          (big ? 3 : 0) +
          '" fill="#7050df"><title>' +
          stamp(data.length - i) +
          " · " +
          data[i] +
          " постов</title></circle>",
      )
      .join("") +
    "</svg>"
  );
}
function stamp(h) {
  return new Date((D.end - h * 3600) * 1000).toLocaleString("ru", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });
}
function update() {
  hours = +$("period").value;
  $("info").textContent =
    stamp(hours) +
    " – " +
    stamp(0) +
    " · местное время · сравнение с предыдущим периодом той же длины";
  rows = rank(
    D.items,
    hours,
    $("cat").value,
    $("search").value,
    $("geo").value,
    $("sort").value,
  );
  $("count").textContent = "Темы · " + rows.length;
  $("list").innerHTML =
    rows
      .map(
        (r, i) =>
          '<button class="row" onclick="show(' +
          i +
          ')"><span><b>' +
          (r.found ? "✦ " : "") +
          esc(r.name) +
          "</b><small>" +
          esc(r.cat) +
          "</small></span>" +
          graph(r) +
          "<b>" +
          r.n +
          "</b><span>" +
          r.a +
          '</span><b class="' +
          (r.prev ? (r.score >= 0 ? "up" : "down") : "") +
          '">' +
          pct(r) +
          "</b></button>",
      )
      .join("") ||
    "<p>" +
      esc(
        !D.recent
          ? D.running
            ? "Идёт сбор. Страница обновится автоматически."
            : "За сутки в базе нет постов. Проверьте итог сбора вверху страницы."
          : "Нет постов по этим фильтрам. Выберите период за сутки или сбросьте фильтры.",
      ) +
      "</p>";
  show(0);
}
function show(i) {
  let r = rows[i],
    p = $("panel");
  document
    .querySelectorAll("button.row")
    .forEach((el, j) => el.classList.toggle("active", i == j));
  if (!r) {
    p.textContent = D.archive.length
      ? "Последние совпадения за неделю"
      : "Когда появятся данные, здесь будут график и идеи для публикации.";
    for (let [q, t] of D.archive) {
      let line = document.createElement("p");
      line.textContent = q + " · " + new Date(t * 1000).toLocaleString("ru");
      p.append(line);
    }
    return;
  }
  let t = esc(r.name);
  p.innerHTML =
    '<small class="tag">' +
    esc(r.cat) +
    " / " +
    (i + 1) +
    " из " +
    rows.length +
    "</small><h2>" +
    t +
    "</h2><b>" +
    r.n +
    " постов</b> · " +
    r.a +
    " авторов · ранее " +
    r.prev +
    '<div class="chart">' +
    graph(r, true) +
    '</div><section class="muted"><span>−' +
    2 * hours +
    ' ч</span><span style="margin:auto">−' +
    hours +
    " ч</span>Конец периода</section><details><summary>Примеры публикаций · " +
    esc(r.source) +
    "</summary>" +
    r.posts
      .slice(0, 4)
      .map(
        (x) =>
          "<p><b>@" +
          esc(x.a) +
          "</b> · " +
          stamp(x.h + 1) +
          "<br>" +
          esc(x.b) +
          (x.l
            ? ' <a target="_blank" rel="noopener noreferrer" href="' +
              encodeURI(x.l) +
              '">Открыть</a>'
            : "") +
          "</p>",
      )
      .join("") +
    '</details><hr><section><b>Черновик поста</b><select class="right" id="format"><option>Дискуссия</option><option>Советы</option><option>Личный опыт</option></select></section><textarea id="draft" rows="5" aria-label="Текст поста"></textarea><section><button class="primary" id="copy">Копировать</button><small id="length"></small></section>';
  function fill() {
    let key = JSON.stringify([r.name, r.source, $("format").selectedIndex]),
      d = $("draft");
    d.value =
      drafts[key]?.text ??
      [
        "«" +
          r.name +
          "» — вокруг этой темы много споров. Какое популярное мнение вы бы оспорили? Приведите один пример из жизни.",
        "Собираю короткую памятку по теме «" +
          r.name +
          "». Какой один совет сэкономил бы вам месяц проб и ошибок?",
        "Что изменило ваш взгляд на тему «" +
          r.name +
          "»? Расскажите, как думали раньше и какой случай заставил передумать.",
      ][$("format").selectedIndex];
    d.oninput = (e) => {
      if (e) drafts[key] = { text: d.value, edited: true };
      $("length").textContent = d.value.length + " знаков";
      $("copy").textContent = "Копировать";
    };
    d.oninput();
  }
  $("format").onchange = fill;
  fill();
  $("copy").onclick = async () => {
    try {
      await navigator.clipboard.writeText($("draft").value);
      $("copy").textContent = "Скопировано";
    } catch {
      $("draft").select();
      $("copy").textContent = "Нажмите Ctrl+C";
    }
  };
}
$("csv").onclick = () => {
  let lines = [
    [
      "Тема",
      "Категория",
      "Запрос",
      "Посты",
      "Ранее",
      "Авторы",
      "Рост",
      "Часы",
      "Конец",
      "Демо",
    ],
    ...rows.map((r) => [
      r.name,
      r.cat,
      r.source,
      r.n,
      r.prev,
      r.a,
      pct(r),
      hours,
      stamp(0),
      D.demo,
    ]),
  ];
  let a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob(
      [
        "\ufeff" +
          lines
            .map((line) =>
              line
                .map(
                  (x) =>
                    '"' +
                    String(x)
                      .replace(/^[=+@-]/, "'$&")
                      .replaceAll('"', '""') +
                    '"',
                )
                .join(";"),
            )
            .join("\n"),
      ],
      { type: "text/csv" },
    ),
  );
  a.download = "pulse.csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
for (let id of ["period", "cat", "geo", "sort", "search"])
  $(id).oninput = update;
update();
