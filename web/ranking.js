function rank(items, hours, category, search, g, k) {
  const rows = [];
  for (let item of items) {
    if (
      (category && item.cat != category) ||
      !item.name.toLowerCase().includes(search.toLowerCase())
    )
      continue;
    let bins = Array(2 * hours).fill(0),
      authors = new Set(),
      posts = [];
    for (let [country, postsByRegion] of Object.entries(item.geo)) {
      if (g && (g == "known" ? country == "Не определено" : country != g))
        continue;
      for (let [h, a, b, l] of postsByRegion)
        if (h < bins.length) {
          bins[h]++;
          if (h < hours) {
            if (a) authors.add(a);
            if (b) posts.push({ h, a, b, l });
          }
        }
    }
    let sum = (ns) => ns.reduce((x, y) => x + y, 0),
      n = sum(bins.slice(0, hours)),
      prev = sum(bins.slice(hours));
    if (n)
      rows.push({
        ...item,
        bins,
        n,
        prev,
        a: authors.size,
        posts: posts.sort((x, y) => x.h - y.h),
        growth: prev ? Math.round((100 * (n - prev)) / prev) : -101,
        score: n - prev,
      });
  }
  rows.sort((a, b) => b[k] - a[k] || b.n - a.n);
  return rows;
}
if (typeof module !== "undefined") module.exports = rank;
