(function () {
  "use strict";
  if (!matchMedia("(max-width: 47.99rem)").matches) return;

  const SHORT_ROW = 70, FIGURE_CELL = 18, SHORT_VALUE = 12;
  for (const table of document.querySelectorAll(".paper table")) {
    const columns = table.querySelectorAll("thead tr:last-child th").length;
    const longest = Math.max(...[...table.querySelectorAll("tbody td")].map((td) => td.textContent.trim().length));
    const widest = Math.max(...[...table.querySelectorAll("tbody tr")].map((tr) => tr.textContent.trim().length));
    if (columns <= 2 || (columns <= 4 && widest <= SHORT_ROW)) table.classList.add("compact", ...(columns > 2 && longest <= FIGURE_CELL ? ["figures"] : []));
    else table.classList.add(longest <= SHORT_VALUE ? "fields" : "stack");
  }

  const element = (tag, className, ...nodes) => {
    const made = document.createElement(tag);
    if (className) made.className = className;
    made.append(...nodes);
    return made;
  };

  function drawn(node) {
    const kids = [...node.children].map(drawn), text = node.textContent;
    switch (node.localName) {
      case "mfrac": return element("span", node.querySelector("mtext") ? "frac words" : "frac", ...kids);
      case "msub": return element("span", "", kids[0], element("sub", "", ...kids[1].childNodes));
      case "msup": return element("span", "", kids[0], element("sup", "", ...kids[1].childNodes));
      case "mi": return text.length === 1 ? element("i", "", text) : element("span", "", text);
      case "mo": return element("span", /[=+]/.test(text) ? "op" : "", text);
      case "mn": case "mtext": return element("span", "", node.getAttribute("data-short") || text);
      default: return element("span", "", ...kids);
    }
  }

  for (const math of document.querySelectorAll(".paper math")) {
    const groups = [[]];
    for (const child of math.firstElementChild.children) {
      if (child.localName === "mspace") groups.push([]);
      else groups[groups.length - 1].push(drawn(child));
    }
    const shown = element("div", "formulas", ...groups.map((nodes) => element("span", "formula", ...nodes)));
    shown.setAttribute("aria-hidden", "true");
    math.classList.add("read");
    math.before(shown);
  }
})();
