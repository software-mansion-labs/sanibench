(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.SaniProfile = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const POLICY = { m: "must", k: "keep", i: "ignore" };
  const SCOPE_OF = { organization: "organizations", public_body: "public_bodies" };

  function movedSwitches(tool, policies, on) {
    return (tool.setup || []).filter(([, covers], k) => covers.some((i) => policies[i] === "m") !== (on[k] === "1")).map(([name]) => name);
  }

  function make(data) {
    const CLASSES = data.classes, CATS = data.categories, PRESETS = data.presets, OFFICIAL = PRESETS[0];
    const CAT = Object.fromEntries(CATS.map((cat) => [cat.id, cat]));
    const SETS = data.documents.map((one) => one.name);

    function copyOf(p) {
      const copy = { policies: p.policies, organizations: p.organizations, public_bodies: p.public_bodies, documents: p.documents,
        base: p.base || p.name };
      if (p.held) copy.held = p.held;
      return copy;
    }
    function same(a, b) {
      return a.policies === b.policies && a.organizations === b.organizations && a.public_bodies === b.public_bodies
        && a.documents === b.documents;
    }
    function presetOf(profile) { return PRESETS.find((p) => same(p, profile)) || null; }
    function baseOf(profile) { return PRESETS.find((p) => p.name === profile.base) || OFFICIAL; }
    function chosen(preset) { return { profile: copyOf(preset), lang: "" }; }

    function scopedOut(profile, i) {
      const scope = SCOPE_OF[CLASSES[i].holder];
      return Boolean(scope) && profile[scope] === "ignore";
    }

    function setClasses(profile, indices, letter) {
      const letters = profile.policies.split("");
      for (const i of indices) {
        if (CLASSES[i].level === "locked" || scopedOut(profile, i)) continue;
        letters[i] = letter === "default" ? OFFICIAL.policies[i] : letter;
      }
      return { ...profile, policies: letters.join("") };
    }

    function categoryLetter(profile, cat) {
      const letters = new Set(cat.classes.map((i) => profile.policies[i]));
      return letters.size === 1 ? [...letters][0] : "mixed";
    }

    function setScope(profile, scope, value) {
      const next = { ...profile, [scope]: value };
      if (scope === "organizations") next.public_bodies = value === "ignore" ? "ignore" : OFFICIAL.public_bodies;
      const letters = next.policies.split(""), held = (profile.held || OFFICIAL.policies).split("");
      CLASSES.forEach((one, i) => {
        const was = scopedOut(profile, i), now = scopedOut(next, i);
        if (now && !was) { held[i] = letters[i]; letters[i] = "i"; }
        else if (was && !now) letters[i] = held[i];
      });
      return { ...next, policies: letters.join(""), held: held.join("") };
    }

    function switchCategories(sw) { return sw.categories.map((id) => CAT[id]); }
    function switchClasses(sw) { return switchCategories(sw).flatMap((cat) => cat.classes); }

    function switchScope(profile, sw) {
      const out = switchCategories(sw).find((cat) => cat.classes.every((i) => scopedOut(profile, i)));
      return out ? SCOPE_OF[CLASSES[out.classes[0]].holder] : null;
    }

    function switchState(profile, sw) {
      if (switchScope(profile, sw)) return "out";
      const free = switchClasses(sw).filter((i) => CLASSES[i].level !== "locked");
      if (free.every((i) => profile.policies[i] === "m")) return "on";
      if (free.every((i) => profile.policies[i] === OFFICIAL.policies[i])) return "off";
      return "mixed";
    }

    function toggle(profile, sw) {
      const now = switchState(profile, sw);
      if (now === "out") return profile;
      return setClasses(profile, switchClasses(sw), now === "on" ? "default" : "m");
    }

    function valid(profile) {
      if (!/^[mki]+$/.test(profile.policies) || profile.policies.length !== CLASSES.length) return false;
      if (!["count", "ignore"].includes(profile.organizations) || !["count", "ignore"].includes(profile.public_bodies)) return false;
      if (profile.organizations === "ignore" && profile.public_bodies !== "ignore") return false;
      return CLASSES.every((one, i) => (one.level === "locked" ? profile.policies[i] === "m" : true)
        && (!scopedOut(profile, i) || profile.policies[i] === "i"));
    }

    function encode(params, view, firstTier) {
      const preset = presetOf(view.profile);
      if (preset && preset !== OFFICIAL) params.set("preset", preset.name);
      if (!preset) {
        params.set("p", view.profile.policies);
        params.set("o", view.profile.organizations === "ignore" ? "i" : "c");
        params.set("b", view.profile.public_bodies === "ignore" ? "i" : "c");
        const base = baseOf(view.profile);
        if (base !== OFFICIAL) params.set("base", base.name);
        if (view.profile.documents && !base.documents) params.set("docs", view.profile.documents);
      }
      if (view.tier !== firstTier) params.set("tier", view.tier);
      if (view.lang) params.set("lang", view.lang);
      return params;
    }

    function decode(params, tiers) {
      const preset = PRESETS.find((p) => p.name === params.get("preset"));
      let profile = copyOf(preset || OFFICIAL);
      if (params.get("p")) {
        const base = PRESETS.find((p) => p.name === params.get("base")) || OFFICIAL;
        const given = { policies: params.get("p"), organizations: params.get("o") === "i" ? "ignore" : "count",
          public_bodies: params.get("b") === "i" ? "ignore" : "count", base: base.name,
          documents: base.documents || (SETS.includes(params.get("docs")) ? params.get("docs") : "") };
        if (valid(given)) profile = given;
      }
      const lang = !profile.documents && ["pl", "en"].includes(params.get("lang")) ? params.get("lang") : "";
      return { profile, lang, tier: tiers.includes(params.get("tier")) ? params.get("tier") : tiers[0] };
    }

    function toml(profile, head) {
      const quoted = (text) => JSON.stringify(text);
      const lines = [...head.comment.map((line) => "# " + line), "[profile]", 'name = "reader"', `title = ${quoted(head.title)}`,
        `source = ${quoted(head.source)}`, `organizations = "${profile.organizations}"`, `public_bodies = "${profile.public_bodies}"`,
        ...(profile.documents ? [`documents = "${profile.documents}"`] : []), "", "[policy]"];
      CLASSES.forEach((one, i) => {
        if (one.level !== "locked") lines.push(`"${one.id}" = "${POLICY[profile.policies[i]]}"`);
      });
      return lines.join("\n") + "\n";
    }

    return { OFFICIAL, copyOf, same, presetOf, chosen, scopedOut, setClasses, categoryLetter, setScope, switchCategories,
      switchClasses, switchScope, switchState, toggle, encode, decode, toml, baseOf };
  }

  return { make, movedSwitches };
});
