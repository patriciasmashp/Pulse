const assert = require("node:assert/strict");
const rank = require("../web/ranking.js");
const items = [
  {
    name: "Бег",
    cat: "Спорт",
    geo: {
      Россия: [
        [0, "A"],
        [1, "A"],
        [2, "B"],
        [4, "C"],
      ],
      "Не определено": [[0, "D"]],
    },
  },
  { name: "Сон", cat: "Здоровье", geo: { Россия: [[0, "B"]] } },
];
const [first, second] = rank(items, 2, "", "", "", "growth");
assert.equal(first.n, 3);
assert.equal(first.a, 2);
assert.equal(first.prev, 1);
assert.equal(first.growth, 200);
assert.equal(second.prev, 0);
assert.equal(rank(items, 2, "Спорт", "бег", "known", "score")[0].growth, 100);
assert.equal(rank(items, 2, "Спорт", "", "Казахстан", "score").length, 0);
