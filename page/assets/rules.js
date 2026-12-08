(function () {
  "use strict";
  const { h, fill, count } = window.SaniUI;

  function make({ data, words: W, profile: P }) {
    const SET = Object.fromEntries(data.documents.map((one) => [one.name, one]));
    const LISTS = [["m", W.rules_must], ["k", W.rules_keep], ["i", W.rules_ignore], ["mixed", W.rules_mixed]];
    const pop = h("div", { class: "mpop rules", id: "rules-pop", popover: true });
    document.body.append(pop);

    function counted(profile) {
      const set = SET[profile.documents];
      return set ? fill(W.rules_records, { title: set.title, count: count(set.count) }) : W.rules_all;
    }

    function listed(profile) {
      return LISTS.flatMap(([letter, label]) => {
        const groups = data.tabs.map((tab) => [tab.name, data.categories
          .filter((cat) => cat.tab === tab.id && P.categoryLetter(profile, cat) === letter).map((cat) => cat.name)])
          .filter(([, names]) => names.length);
        if (letter === "mixed" && !groups.length) return [];
        return [h("dt", null, label), groups.length
          ? groups.map(([tab, names]) => h("dd", null, h("p", { class: "mpop-label" }, tab),
            h("ul", { class: "points" }, names.map((name) => h("li", null, name)))))
          : h("dd", null, W.rules_none)];
      });
    }

    function describe(title, profile) {
      return [h("p", { class: "mpop-head" }, h("strong", null, title)),
        h("dl", { class: "example" }, h("dt", null, W.rules_counted), h("dd", null, counted(profile)),
          data.scopes.flatMap((scope) => [h("dt", null, scope.name),
            h("dd", null, profile[scope.id] === "count" ? W.counted : W.not_counted)])),
        h("dl", { class: "mpop-rules" }, listed(profile))];
    }

    function button(title, profile) {
      return h("button", { type: "button", class: "q mq", popovertarget: pop.id, "aria-expanded": "false",
        "aria-label": fill(W.hint_for, { name: title }), onclick: () => pop.replaceChildren(...describe(title, profile())) }, "i");
    }

    return { button };
  }

  window.SaniRules = { make };
})();
